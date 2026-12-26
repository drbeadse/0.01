#!/usr/bin/env python3
"""Live paper engine: real-time price and order book from Bitstamp WebSocket, decisions every closed 5-minute bar by frozen bot code
(V7 = V6 plus a short sleeve while the core target is 25% or less is the main account; V6, V5, V4, V3 core and the older D stay as controls), live monitor and history monitor pages, self-check and diagnostics, daily plan, self-review, fill audit and automatic data tests, per-second market awareness, public-data collector, paper carry account,
learning layer once a day, local Hebrew report page, optional Telegram.
7.0: a real-money executor for CEX.IO Spot Trading (livebot.py), off by default, then shadow (paper fills on live CEX.IO prices), then live
only after a passed connection test and a typed confirmation. Keys stay in secrets/ on this computer and never appear on a page or in a log."""
import os
# 9.9.3 (audit K12): the numeric libraries (OpenMP / OpenBLAS / MKL) use one thread. On a busy PC their default (every core) made the
# daily prep 25-30 times slower and the plan for real money 15-17 minutes late; with one thread prep takes 34-64 s even under load.
# Set before numpy / sklearn are imported (they read it once); a value already set outside (START_WINDOWS.cmd, the shell) is kept.
for _k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'): os.environ.setdefault(_k,'1')
import sys,json,time,threading,queue,collections,urllib.request,hashlib,asyncio,traceback,subprocess,importlib.util,gzip,shutil,datetime as dt
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from types import SimpleNamespace as NS
HOME=os.environ.setdefault('BOT_HOME',os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
# V0.11 (stage 0, S0-22: engine_safety.startup_lock, default on): one engine per bot folder, taken before anything reads or writes state.
# Until V0.10 the only guard was one_instance() in __main__, after the restore, the move back, the continue, the migration, the history
# merge and the executors' saves had run: a second copy of this folder (the autostart next to a double click, while the first copy was
# too busy to answer its 1.5 s ping) moved the running copy's state aside, or saved an older state.json over its newer order. Now
# HOME/engine.lock (an OS lock the OS frees when the process ends) is taken here: a second start of this folder exits with 3, and an
# import of the engine (evaluate.py, a wrapper) takes it too or stops. A lock file that cannot be opened (a read-only folder) is told and
# the start goes on as V0.10. Off: no lock, one_instance() in __main__ only (V0.10). Stdlib modules only above numpy.
import instlock as ILK, upgrade as UPG
STARTLK=dict(on=ILK.on(HOME),lock=None,guard=None)
if STARTLK['on'] and (__name__=='__main__' or not os.environ.get('BOT_TEST_BASE')):
    STARTLK['lock']=ILK.acquire(HOME,wait_s=10 if __name__=='__main__' else 0)
    if STARTLK['lock'] is None:
        if __name__=='__main__':
            print('This bot folder already runs (engine.lock is held by another copy of the bot). Close the other window first.',flush=True)
            ILK.open_page(HOME); sys.exit(3)
        raise SystemExit('The bot runs in this folder now (engine.lock is held): import the engine from a copy of the folder (evaluate.py, tools).')
    if STARTLK['lock']==ILK.UNAVAILABLE: print('engine.lock could not be opened in this folder: the start goes on without the folder lock (as V0.10).',flush=True)
try:      # V0.11 (S0-23, continuity.safe_move): a continue or a move back that a crash or a power cut cut in the middle is undone first
    _rtx=UPG.recover_tx(HOME,print,min_age_s=0 if STARTLK['lock'] not in (None,ILK.UNAVAILABLE) else 600)
    if _rtx: print('continue recovery:',json.dumps(_rtx,ensure_ascii=False))
except Exception as _e: print('continue recovery failed:',type(_e).__name__,_e)
# the computer-wide guard of one_instance() (another bot on this computer, maybe from an older folder) is taken here too, before anything
# reads state. Held by another bot: this start ends now, unless it must stop that bot first (a staged continue, or the automatic continue
# of a folder without state: the V0.03 flow); then only a confirmed stop moves anything (UPG.REQUIRE_STOPPED), and the start goes on only
# once the guard is free (after the continue below).
if STARTLK['on'] and __name__=='__main__' and ILK.guard_applies(HOME):
    STARTLK['guard']=ILK.guard()
    if STARTLK['guard']=='held' and not UPG.handoff_pending(HOME):
        print('Another copy of the bot is already running on this computer (maybe from an older folder). Close it first: Task Manager, python.exe. Two copies share one account and one memory.',flush=True)
        sys.exit(3)
    UPG.REQUIRE_STOPPED=STARTLK['guard']=='held'
import numpy as np,pandas as pd,websockets
from aware import Aware
from collector import Collector
import collector as CLM
import planner as PL
import loop as LP, brainshadow as BSH, analyst as AN, fwdplan as FP, aibrain as AB, ruletest as RT, pathmodel as PM, localbrain as LBR, audit as AUD, obmodel as OBM
import registry as REG, events as EVT, futuremap as FM, alloc as ALC
import errors as ERR, tfengine as TFE, portfolio as PMG, steps as STP
import factory as FAC, harness as HNS, rangemodel as RGM, targets as TGT, playbook as PBK, stress as STR, learning as LRN, causechain as CCH, execution as EXE, scanner as SCAN, ready as RDY, f4 as F4M
import horizons as HZM, pathwin as PWN, tfsim as TFS, liqmap as LQM, books as BKS     # 9.9.1: every horizon, any window, all time frames daily, the liquidation map, two books
import lab as LB
from fills import FillAudit
import replay as RP
import selfcheck as SC
import mtf as MT
import math
import selfcorr as SCR, ops as OPS, expect as EX, predlog as PLG
import swing as SWG, v8cand as V8, brain as BR
import livebot as LV, declines as DC, inspect, secrets as _secrets
import recorder as RCD, verify as VF, macro as MC
import lablive as LBX, swings_live as SWLV, forecasts as FCX, r13 as R13, scorecard as SCX
import accounts as ACX, margin as MGN
import health as HLT, snapshots as SN, board as BD, missed as MS, requirements as RQ
import harvest as HV
import pickle
import risk as RSK, allocator as ALCR, statemachine as SMX, surprise as SPX      # 9.9.3 batch C5: Risk Authority, sleeve caps, market state, surprise monitor
import scenlive as SCNL                                                         # 9.9.6: the scenario engine (shadow planner, live paper run)
for d in ('data/historical','data/updates','state','learn'): os.makedirs(f'{HOME}/{d}',exist_ok=True)
WS=os.environ.get('BOT_WS_URL','wss://ws.bitstamp.net'); REST=os.environ.get('BOT_REST_URL','https://www.bitstamp.net/api/v2/ohlc/btcusd/')
GH=os.environ.get('BOT_GH_BASE','https://api.github.com/repos/ff137/bitstamp-btcusd-minute-data/contents')
LIVE=f'{HOME}/data/live_1min.csv'; CFG=f'{HOME}/config.json'; RUN=f'{HOME}/state/run.json'; LED=f'{HOME}/state/ledger.csv'; LEDP=f'{HOME}/state/ledger_prep.json'; LOG=f'{HOME}/state/history.csv'; LED3=f'{HOME}/state/ledger_v3.csv'; LOG3=f'{HOME}/state/history_v3.csv'; BF3=f'{HOME}/state/baseline_v3.json'; LED4=f'{HOME}/state/ledger_v4.csv'; LOG4=f'{HOME}/state/history_v4.csv'; BF4=f'{HOME}/state/baseline_v4.json'; LED5=f'{HOME}/state/ledger_v5.csv'; LOG5=f'{HOME}/state/history_v5.csv'; BF5=f'{HOME}/state/baseline_v5.json'; JRN=f'{HOME}/state/journal.csv'; LED6=f'{HOME}/state/ledger_v6.csv'; LOG6=f'{HOME}/state/history_v6.csv'; BF6=f'{HOME}/state/baseline_v6.json'; LABF=f'{HOME}/state/lab.json'
PKG='BTC_Bot_Live_v0.11.zip'                 # V0.11 (the series V0.01 started after 9.9.24; upgrade.vkey orders it after every 9.x)
LOGC=f'{HOME}/state/history_controls.csv'
LOGN=f'{HOME}/state/history_v7n.csv'; LOGNS=f'{HOME}/state/history_v7ns.csv'; PFF=f'{HOME}/state/pf.json'; LOGV=f'{HOME}/state/history_v7v.csv'; LEDV=f'{HOME}/state/ledger_v7v.csv'; LOGS1=f'{HOME}/state/history_s1.csv'; LEDS1=f'{HOME}/state/ledger_s1.csv'; S1F=f'{HOME}/state/s1_start.txt'
LED7=f'{HOME}/state/ledger_v7.csv'; LOG7=f'{HOME}/state/history_v7.csv'; BF7=f'{HOME}/state/baseline_v7.json'; PINR=f'{HOME}/state/pinned_rate.csv'; PINF=f'{HOME}/state/pinned_funding.csv'
import tools as TL
import opps as OPP
RESTORED=None
try:
    if os.path.isfile(f'{HOME}/restore/pending.zip') and not TL.bot_running(HOME,int(os.environ.get('BOT_PORT') or 0)): RESTORED=TL.apply_pending_restore(HOME,PKG,print)
except Exception as _e: print('restore failed:',type(_e).__name__,_e)
import upgrade as UPG
MIGRATED=None; CONTINUED=None
if os.path.isfile(f'{HOME}/state/move_back.flag'):       # V0.03: the page asked to give the state back to the folder it came from
    try:
        os.remove(f'{HOME}/state/move_back.flag'); _mb=UPG.move_back(HOME,print); print('move back:',_mb)
        if _mb.get('ok'):
            open(f'{HOME}/{UPG.NO_CONTINUE}','w',encoding='utf-8').write('הוחזר לתיקייה הקודמת; התיקייה הזו לא ממשיכה לבד.\n'); sys.exit(6)
    except SystemExit: raise
    except Exception as _e: print('move back failed:',type(_e).__name__,_e)
try:      # V0.03 (continuity.auto): a new folder continues the previous one by itself (its bot is stopped first; real money stays as it was)
    # V0.10: a continue the user staged on the control page is applied even when the automatic one is off (after a move back, continuity.auto
    # false, or not on Windows); until V0.09 the bot restarted, said it continues, and nothing moved
    if (UPG.continue_on(HOME) or UPG.continue_staged(HOME)) and not TL.bot_running(HOME,int(os.environ.get('BOT_PORT') or 0)): CONTINUED=UPG.auto_continue(HOME,print)
except Exception as _e: print('continue failed:',type(_e).__name__,_e); CONTINUED=dict(ok=False,error=f'{type(_e).__name__}: {_e}'[:200])
if (CONTINUED or {}).get('upgraded'):      # V0.11 (release check): this folder was only the source of an in-place upgrade; the bot is in the folder that was upgraded
    print(CONTINUED['error'],flush=True)
    try: os.makedirs(f'{HOME}/state',exist_ok=True); open(f'{HOME}/state/guardian.stop','w',encoding='utf-8').write('upgrade: this folder runs no bot\n')          # the guardian START_WINDOWS.cmd started here ends too
    except OSError: pass
    sys.exit(8)
if STARTLK.get('guard')=='held':          # V0.11 (S0-22): the other bot on this computer must have exited before this start goes on
    if not ILK.guard_wait(60):
        print('Another copy of the bot is still running on this computer (maybe from an older folder). Close it first: Task Manager, python.exe.',flush=True); sys.exit(3)
    STARTLK['guard']='ok'
try:
    if not TL.bot_running(HOME,int(os.environ.get('BOT_PORT') or 0)): MIGRATED=UPG.apply_migration(HOME,print)
    UPG.record_install(HOME)
except Exception as _e: print('migration failed:',type(_e).__name__,_e); MIGRATED=dict(ok=False,error=f'{type(_e).__name__}: {_e}'[:200])
import confload as CFL
CONFMISS=None if os.path.exists(CFG) else CFL.back(CFG,f'{HOME}/{CFL.KEEP}')          # V0.11 (release check): a config.json that is gone comes back from the settings read last, not as the package's defaults
if not os.path.exists(CFG): shutil.copy(f'{HOME}/config.example.json',CFG)
conf,CONFNOTE=CFL.load(CFG,f'{HOME}/{CFL.KEEP}',tries=5)          # V0.11 (release check): a config.json that cannot be read no longer keeps the bot down (confload.py)
CONFNOTE=CONFNOTE or CONFMISS
if CONFNOTE: print('config.json:',CONFNOTE,flush=True)
PORT=int(os.environ.get('BOT_PORT',conf.get('port',8765)))
import lineage as LIN, basepoint as BPT, gbm28 as GB28, analog2 as AN2, magnitude as MGT, attrib as ATR, crowd as CRW, markouts as MKO, trials as TRLM, seqtest as SQT, venueagg as VAG, aisuper as AIS
LINEAGE=None
try:      # V0.03 (continuity.merge): the history of earlier folders, of the package's baseline and of staged backup zips, added before anything reads state
    if (conf.get('continuity') or {}).get('merge',True) and not TL.bot_running(HOME,int(os.environ.get('BOT_PORT') or 0)):
        LINEAGE=LIN.merge_all(HOME,print,since=LP.FAM_SINCE,srcs=LIN.sources(HOME,folders=UPG.continue_on(HOME),foreign=bool((conf.get('continuity') or {}).get('lineage_foreign',False))))
except Exception as _e: print('lineage failed:',type(_e).__name__,_e); LINEAGE=dict(error=f'{type(_e).__name__}: {_e}'[:200])
import consent as CNSN
CNSN.CFG.update({k_:v_ for k_,v_ in (conf.get('consent') or {}).items() if k_ in CNSN.CFG}); CNSN.LOG_PATH=f'{HOME}/state/consent_log.jsonl'      # V0.03: approvals without typing
def consent_ok(kind,b):
    """V0.03: the action's approval from a request body: a click, a one-time ticket (critical actions), or the old phrase"""
    return CNSN.ok(kind,(b or {}).get('confirm'))
def consent_err(kind): return CNSN.err(kind)
def consent_preview(kind,b):
    """V0.03: what a critical action will do, in numbers, for the confirm window (computed now, from the account's own figures)"""
    acct_=str((b or {}).get('acct') or 'main'); bot_=None
    try: bot_=ACCTS.get(acct_) or LVB
    except Exception: pass
    out_=[]
    try:
        q_=(bot_.last_quote if bot_ else None) or {}; bal_=(bot_.last_bal if bot_ else None) or {}; px_=float(q_.get('mid') or 0) or float(S.get('price') or 0)
        md_=(bot_.st.get('mode') if bot_ else None) or 'off'
        if kind=='live_on' and bot_:
            # V0.10: the real account's balances read now (right after the keys are saved nothing had read them: the window said 0$ while the account held dollars)
            try: bal_=bot_.real_balances() or {}
            except Exception as e_: out_.append(f'היתרה בחשבון לא נקראה עכשיו ({type(e_).__name__}).'); bal_={}
        btc_=float((bal_.get('BTC') or {}).get('total') or 0); usd_=float((bal_.get('USD') or {}).get('total') or 0)
        if kind=='liquidate' and md_=='off' and (not bot_ or bot_.safe('liq_off_refuse',True)): out_.append(bot_.LIQ_OFF if bot_ else 'אין חשבון אמיתי')      # V0.10: the window promised a sale that could not happen (live.safety.liq_off_refuse)
        elif kind=='liquidate': out_.append(('(הצללה: על נייר בלבד) ' if md_=='shadow' else '')+f'יימכרו {btc_:.8f} BTC, כ-{btc_*px_:,.2f}$ במחיר {px_:,.1f}$, במחיר השוק; המסחר ייעצר.')
        elif kind=='harvest_sell_all':
            L_=((bot_.st.get('harvest') or {}).get('real') or {}).get('lots') or []; q__=sum(float(l_.get('q') or 0) for l_ in L_)
            out_.append(f'יימכרו {len(L_)} מנות של הקציר, {q__:.8f} BTC, כ-{q__*px_:,.2f}$, במחיר השוק; הקציר יושהה.')
        elif kind=='live_on': out_.append(f'בחשבון: {usd_:,.2f}$ ו-{btc_:.8f} BTC (שווי כ-{usd_+btc_*px_:,.2f}$). הבוט ישלח פקודות אמיתיות בתוך התקציבים של כל מסלול.')
        elif kind in ('resume','twin'):
            H_=[h_ for h_ in (bot_.st.get('halts') or []) if (h_.get('kind')=='twin')==(kind=='twin')]
            out_.append('העצירות שיוסרו: '+('; '.join(f"{h_.get('kind')}: {str(h_.get('reason'))[:120]}" for h_ in H_) or 'אין כרגע עצירה כזו'))
        elif kind=='account_remove': out_.append(f"החשבון '{str((b or {}).get('name') or '')[:40]}' יוסר מהבוט, וקובץ המפתחות שלו יימחק מהתיקייה.")
        elif kind=='verify_exec':
            L__=bot_.venue.limits() if (bot_ and getattr(bot_,'venue',None) is not None and hasattr(bot_.venue,'limits')) else None
            m__=L__.min_usd(px_)*1.1 if (L__ and px_) else None
            out_.append(f"פקודה 1: קנייה post-only במחיר ה-ask (כ-{m__:.2f}$). אם הבורסה דוחה אותה, post-only מוכח; אם היא מתמלאת, הדגל לא נאכף והביטקוין נמכר מיד בחזרה." if m__ else 'פקודה 1: קנייה post-only במחיר ה-ask, בגודל המינימום.')
            out_.append('פקודה 2 (אם הראשונה לא התמלאה): קנייה מיידית בגודל המינימום ומכירה מיידית בחזרה, למדידת עמלת ה-taker. העלות הצפויה: 3 עד 10 סנט.')
        elif kind=='backup_keys': out_.append('הקובץ יכלול את מפתחות הבורסה. שמור אותו רק במקום שלך; מי שמחזיק בו יכול לסחור בחשבון.')
        elif kind.startswith('margin_'):
            m_=(MARG.get(acct_) or next(iter(MARG.values()),None)) if MARG else None
            out_.append(f"חשבון המרג'ין: {str(getattr(m_,'name',acct_))}. שורט במינוף: ההפסד יכול לעבור את הסכום בחשבון המרג'ין." if m_ else "אין חשבון מרג'ין מוגדר.")
    except Exception as e_: out_.append(f'לא חושב: {type(e_).__name__}')
    K_=CNSN.KINDS.get(kind) or ('?','?',False,None,'')
    return dict(what=K_[4],lines=out_)
def cfgv(sec,key,default):
    """9.9.3: one switch of config.json (section 'data', 'rules' or 'engine_safety'); a missing section or key gives the default."""
    try:
        v=(conf.get(sec) or {}).get(key,default); return default if v is None else v
    except Exception: return default
ES=lambda k,d=True: cfgv('engine_safety',k,d)      # safety and correctness switches of the engine (default on)
# V0.06 (the research: one decision path, a light loop): parts with no route to the goal or no test behind them are frozen. The code stays;
# config.json "freeze": {"<key>": false} brings one back. A section of its own, so a config.json that names engine_safety.arena true still freezes it.
FREEZE={'arena':('הזירה ומחולל הכללים','אף אלוף לא עבר את הכספת; מאות כללים בכל שעה עולים במעבד ובזיכרון במחשב של 4GB'),
        'multi':('מטבעות נוספים וחוזים על נייר','לא ספוט ביטקוין ואין להם מסלול לכסף; הורדת אלפי קבצים'),
        'futx':('רשת הבדיקה של החוזים','דורשת מפתח בדיקה, ואין לה קשר למטרה של חשבון ספוט'),
        'ideas':('רעיונות ממודל שפה לזירה','הזירה מוקפאת; המפקח (aisuper) מחליף אותם בהצעות שנרשמות כהשערות'),
        'scen_bar':('מנוע התרחישים בכל נר','לא עבר מבחן; נשאר רק הצל של הליבה'),
        'analog':('מצבים דומים כמקור חי','נכשלו בלוח (analog_1d/7d); נשארים הקשר בלבד'),
        'margin_live':("שלב הכסף האמיתי של המרג'ין",'אין חשבון מרג׳ין מאומת; השורט נשאר על נייר')}
FRZ=lambda k: bool(cfgv('freeze',k,True))
# V0.06: the engine switches V0.06 added (default on), for the safety page; a change made there (with its reason) is kept in
# state/engine_safety_set.json and applied over config.json at every start
ENGINE_V006=dict(twins_guard='V0.08: בוט נוסף עם מפתח של אותו חשבון חוסם קניות',dd_flow_adjusted='V0.08: תקציב הירידה בלי הפקדות ומשיכות, מאז נקודת ההתחלה',paper_daily='חשבונות הנייר פעם ביום',one_paper_v006='ההחלטה האחת בנייר עד בחירה מחדש',onchain_hold='החזקת היעד בתקלת on-chain',
                 halt_entry_v006='מעבר חד-פעמי למצב עצירה entry',spot_bench_v006='המדד הספוטי v7ns',real_twr='מדד החשבון האמיתי משוקלל זמן',one_clean_voters='בלי מצביעים שנכשלו',
                 stall_prep='שומר התקיעה גם בהכנה',stall_tg='טלגרם לפני הפעלה מחדש',backup_in_jobs='הגיבוי בתור העבודות',markouts='markouts ודוח עלויות',
                 venue_agg='אגרגטים של הספר',venue_health='בריאות הזירה',data_alerts='התראות נתונים',gov_delay='השהיית 24 שעות לשינוי שמגדיל סיכון',
                 decision_meta='גרסה ו-hash בכל החלטה',board_failed_zero='משקל 0 למקור שנכשל',aisuper='המפקח (Claude)')
# V0.10: the governance fixes of V0.10, each with its own switch (off = V0.09's behaviour)
ENGINE_V006.update(gov_own_acct='V0.10: בקשה ממתינה לקציר בכסף אמיתי מופעלת רק בחשבון שלה (לא בחשבון הראשי כשהחשבון שלה הוסר), והסרת חשבון מבטלת את הבקשה שלו',
                   gov_apply_lock='V0.10: בקשה שהגיע זמנה מופעלת תחת הנעילה של החשבון; ביטול או "כבה את כל הכסף האמיתי" בזמן הניסיון מחזירים את הקציר למצבו הקודם',
                   gov_stop_ends='V0.10: מכירת חירום ו"כבה את כל הכסף האמיתי" מבטלות בקשה ממתינה לקציר בכסף אמיתי, ובקשה שהגיע זמנה לא מופעלת בזמן עצירה',
                   gov_pre_check='V0.10: בקשה שלא תוכל להיכנס לתוקף (החשבון לא בכסף אמיתי, אין יתרה, חסרים דולרים; מוח AI שלא מועמד לקידום) נדחית מיד, לא אחרי 24 שעות',
                   gov_keep_clock='V0.10: לחיצה נוספת על בקשה שכבר ממתינה לא מתחילה את 24 השעות מחדש')
# V0.11 (stage 0, what the V0.10 final verifier left open), each with its own switch (off = V0.10's behaviour)
ENGINE_V006.update(gov_ai_atomic='V0.11: בקשה ממתינה לסמכות של מוח AI מופעלת ונרשמת בצעד אחד; ביטול בזמן ההפעלה, או שמירה שנכשלה, מחזירים את הסמכות למצבה הקודם, ותשובת הביטול נכונה',
                   gov_halt_warn_follows='V0.11: האזהרה "המסחר בחשבון עצור עכשיו" על בקשת קציר מוצגת רק כש-gov_stop_ends פועל (כשהוא כבוי הבקשה כן מופעלת בזמן עצירה)',
                   gov_page_pre_check='V0.11: הבדיקה של הדף "חשבון אמיתי" (אין יתרה) לפני בקשת קציר בכסף אמיתי פועלת רק כש-gov_pre_check פועל')
# V0.11 (stage 0, batch B5: S0-13, S0-14, S0-15, S0-16 of the audits), each with its own switch (off = V0.10's behaviour)
ENGINE_V006.update(failclosed_parts='V0.11: חלק בטיחות של התוכנית שנכשל (איכות הנתונים, מצב השוק, רשות הסיכון, הלקחים, המקצה) לא נעלם ממנה: הוא חוסם כניסות חדשות, עם התראה',
                   onchain_hold_failsafe='V0.11: כתיבה של קובץ ההחזקה שנכשלה לא מוותרת על החזקת היעד (העותק שבזיכרון גובר עד שכתיבה מצליחה), וקובץ או רשומה שלא נקראו לא משחררים את היעד המופחת (הליבה שומרת את היעד שלה; יעד נמוך יותר של מוח ה-AI או של האלוף עדיין חל)',
                   simrt_money_fail='V0.11: כשהתאום לכסף האמיתי לא נטען, הנר נרשם ככשל של נתיב הכסף עם התראה (לא כנר שהוחלט)')
# V0.11 (stage 0, batch B6: S0-18, S0-19, S0-21 of the audits), each with its own switch (off = V0.10's behaviour)
ENGINE_V006.update(pace_skip_pxd='V0.11: V5 ו-V6 על נייר מסומנים למחיר בין ההרצות רק אחרי הרצה שהצליחה (V5 שנכשל לא מפיל את שאר הנר: הוא מנוסה שוב ומדווח)',
                   replay_follows_freeze='V0.11: מכונת הזמן לא מריצה את הזירה המוקפאת כל שעה, וחלק שהוקפא בכוונה לא מדווח כ"נעצר"',
                   authority_reduce_only='V0.11: מוח AI, הליבה שעוקבת אחרי אלוף, ניסוי ולקח מרחיב הם תמיד הצעה שאתה מאשר (24 שעות). מה עוד הסמכות עושה לבד ומה מחכה לך קובעים המתגים raise_by_owner ו-demote_by_owner (דף הכללים, "הצעות פתוחות")',
                   pace_skip_prep='V0.11: חשבון נייר (D, V3, V4, V5, V6) מסומן למחיר בין ההרצות רק מהרצה של ההכנה הנוכחית; אחד שנכשל בנר הראשון של ההכנה מנוסה שוב בנרות הבאים ומדווח')
# V0.11 (stage 0, batch B7: S0-22 of the audits), with its own switch (off = V0.10's behaviour). Read at the top of this file by instlock.on (config.json,
# then config.example.json, then this page's override in state/engine_safety_set.json): a change takes effect at the next start.
ENGINE_V006.update(startup_lock='V0.11: מנוע אחד לכל תיקיית בוט (engine.lock), נלקח לפני שמשהו קורא או כותב מצב; הפעלה שנייה של אותה תיקייה יוצאת מיד, והשומר של המחשב נלקח לפני השחזור, ההמשך, ההעברה והאיחוד (משתנה בהפעלה הבאה)')
# V0.11 (stage 0, batch B8: S0-27 of the audits), each with its own switch (off = V0.10's behaviour)
ENGINE_V006.update(hb_pulse='V0.11: הדופק (heartbeat.csv, מה שהשומר קורא) נכתב מחוט משלו; חוט משימות הרקע שנתקע לא נראה כמנוע מת, והדופק מודיע כשהוא לא מתקדם 10 דקות',
                   ops_isolated='V0.11: כל משימת רקע של הדקה (הממשל, החיות, בריאות הזירה, התאומים, שורת השירות) בחוט משלה עם מגבלת זמן; משימה תקועה מדווחת פעם אחת ולא מעכבת את האחרות, והדקה לא ממתינה יותר מ-5 שניות לנעילה של חשבון')
# V0.11 (stage 0, batch B9: RISK-1 of the audits, the report's section 2.ב), with its own switch (off = V0.10's behaviour)
ENGINE_V006.update(one_down_only='V0.11: ההחלטה האחת בכסף אמיתי רק מורידה את החשיפה מתחת ל-V7 בלי אישור שלך; צעד מעל V7 רק אחרי לחיצה ו-24 שעות, ולא יותר מהחלק והגבול שאישרת')
# V0.11 stage 1 (batch F1: the field bugs FB-1..FB-4 of the V0.10 run), each with its own switch (off = stage 0's behaviour)
ENGINE_V006.update(hist_replay='V0.11: דף ההיסטוריה עובד שוב, כל החלקים שלו (replay.build: הקוד הקפוא של V7 מתאריך ההתחלה, יום אחרי יום, הדירוג בדיעבד והציפיות מול המציאות; אותם קלטים נותנים אותן החלטות עבר)',
                   integrity_truthful='V0.11: "החלטות קודמות השתנו" אמיתי: מספר אמיתי (לא -1), פנקס שאוחד או שוחזר מתחיל השוואה חדשה עם סיבה, והתראה פעם אחת לכל השוואה שרצה (גם כשהנר שלה נעצר לפני ההתראה)',
                   views_cached='V0.11: הדירוג (/api/audit) ונקודת הבסיס (/api/basepoint) עונים מיד מהתוצאה השמורה, ועבודה ברקע בונה אותן מחדש',
                   view_tmp_safe='V0.11: רשימת קבצים של תצוגה מדלגת על קבצים זמניים של כתיבה אטומית ועל קובץ שנעלם (בלי FileNotFoundError)')
# V0.11 stage 1 (batch F2: the field bugs FB-6..FB-10 of the V0.10 run, truthful status and panels), each with its own switch (off = stage 0's behaviour)
ENGINE_V006.update(swing_truth='V0.11: דף הבקרה ודוח הפספוסים מראים אם התנודה הקצרה סוחרת בכסף אמיתי לפי מה שנתיב הכסף בודק (safety.swing_real וגם האישור), לא לפי האישור לבדו',
                   learning_one_record='V0.11: בלוק המערכת והבדיקה העצמית קוראים רשומה אחת של השכבה הלומדת (גם ריצה מלפני ההפעלה, מהקובץ learn/latest.json)',
                   keyscan_content='V0.11: הבדיקה "מפתחות רק ב-secrets" מסמנת כל קובץ *key*.json מחוץ ל-secrets כמו קודם, חוץ מרשימת מפתחות השורות של האוסף בצורתה המדויקת (מקום, שם ותוכן)',
                   ready_live_truth='V0.11: "מחיר חי" בדף המוכנות הוא העסקה החיה האחרונה שהתקבלה; מסגרת ההחלטה היא בדיקה נפרדת (נכשלת אחרי 30 דקות); מקורות נתונים מאחרים מוצגים עם הסיבה',
                   uptime_v2='V0.11: הזמינות נספרת בדקות שונות, וכל דקה חסרה מסווגת: הבוט לא רץ (לפי זמן ההפעלה של התהליך), רץ בלי דופק (שינה או קפיאה), הפסקה קצרה, או דופק דליל מלפני V0.11',
                   panels_truth='V0.11: לוח ריק אומר למה ומתי יתמלא; מצב השוק ותחזית התנודתיות מוצגים מיד כשהם מחושבים ונשמרים להפעלה הבאה')
# V0.11 stage 1 (batch F3: the field bugs FB-11..FB-14 of the V0.10 run, speed and memory on a 4 GB PC), each with its own switch (off = stage 0's behaviour)
ENGINE_V006.update(view_cache='V0.11: התצוגות הכבדות (x28, שני הספרים, דף הדירוג, הדירוג מול המטרה, החשבונות) עונות מיד מזיכרון, עם הגיל שלהן, ומחושבות מחדש ברקע; בקשה לא מחכה להן יותר מהתקציב',
                   forecast_cache='V0.11: תחזית הטווח היומית של V4 נשמרת בתוך היום ומחושבת מחדש רק ביום חדש או כשהנרות שלה השתנו (אותה תחזית בדיוק)',
                   short_twins_job='V0.11: שני תאומי השורט על הנייר (פעם בשעה) מחושבים אחרי שהתוכניות לכסף האמיתי נמסרו, לא בתוך נתיב הכסף',
                   slo_v2='V0.11: זמן המעבד של כל שלב, ההמתנה של נתיב הכסף, המחקר שרץ לידו, והחלק של הנרות שהתוכנית שלהם בוצעה תוך 60 שניות, בשורת השירות',
                   stream_load='V0.11: היסטוריית הדקות נקראת בחלקים ישר לחוצץ האחד, בלי העותקים המלאים של הטעינה (אותו חוצץ בדיוק, פחות זיכרון בהפעלה)')
# V0.11 stage 1, batch F4 (FB-15): critical events kept in an outbox until a channel delivers them, and shown on every page meanwhile
ENGINE_V006.update(alert_outbox='V0.11: עצירות, תקלות במנוע, התראות שלמות, הפסדים בכסף אמיתי ודולרים בלי בעלים נשמרים בתיבת יציאה עד שהם מגיעים לטלפון, ומוצגים בכל דף כל עוד שום ערוץ לא עובד')
# V0.11 stage 1, batch P58 (the owner's decision, task 58): the pages show the decision threshold as the minimum move, not the fee; an alert
# when CEX.IO starts charging; the rules page's governance for changes that make trading more aggressive
ENGINE_V006.update(fee_display_min_move='V0.11: הדפים והדוחות מראים את סף ההחלטה כתנועה מינימלית ולא את שיעור העמלה (העמלות נשארות בספרים בלבד); כבוי = התצוגה של שלב 0',
                   fee_charge_alert='V0.11: התראה כש-CEX.IO מתחילה לגבות עמלה (מילוי בכסף אמיתי שהעמלה שלו, מהבורסה או מבדיקת היתרה, גדולה מ-0), כי ההחלטות לא סופרות עמלה',
                   route_last_word='V0.11: למסלול יש לכל היותר בקשת אישור ממתינה אחת, ומה שעשית אחרון קובע: בקשה או אישור מאוחרים יותר מחליפים את הממתינה (בקשה שכל המספרים שלה קטנים או שווים שומרת על השעון שלה), והדף מראה את המספרים שייכנסו לתוקף ומתי. גם כל פעולה שלך שמורידה סיכון (כיבוי, השהיה, צל, תקציב קטן יותר, עצירה, שינוי מצב הליבה) מבטלת כל בקשה שממתינה להעלות את אותו דבר, והתשובה של הלחיצה אומרת איזו; בקשה שמגיע זמנה אחרי פעולה כזו לא נכנסת לתוקף',
                   rules_gov='V0.11: שינוי מדף הכללים שהופך את המסחר לאגרסיבי יותר (אחוז נמוך יותר, מסלול שנדלק, גבול שעולה) ממתין 24 שעות וניתן לביטול; הקטנת סיכון חלה מיד')
# V0.11 stage 2, batch S2F: the goal and expectation cards of the risk page (display only)
ENGINE_V006.update(goal_cards='V0.11: כרטיסי המטרה והציפיות בדף סיכון (ירידות, חיכוך, מזל של תזמון, חוגת הגלישה, דגל לרואה חשבון, בורסה שנייה), וההערה "לא ברמת הכספת" בכל מקום שבו כלל G1 אומר שהשער של הקציר עולה כסף. תצוגה בלבד; כבוי = הדפים כמו קודם')
try:
    for k_,x_ in (json.load(open(f'{HOME}/state/engine_safety_set.json',encoding='utf-8')) or {}).items(): conf.setdefault('engine_safety',{})[k_]=x_.get('v')
except Exception: pass
# V0.11 stage 1, batch MB1A: the typed switch registry (M1, policy.py), the persisted guard state (M7, tradestate.py) and the audit journal,
# approvals, manifest and renewal list (T4/T3, auditlog.py). The 'enforce' section (one key per mechanism) and the page's changes to it
# (state/enforce_set.json, applied over config.json at every start, as engine_safety_set.json)
import policy as POL, auditlog as ALG, tradestate as TST
POL.set_engine_switches(ENGINE_V006)
try:
    for k_,x_ in (json.load(open(f'{HOME}/state/enforce_set.json',encoding='utf-8')) or {}).items():
        if k_ in POL.ENFORCE: conf.setdefault('enforce',{})[k_]=x_.get('v')
except Exception: pass
EN=lambda k: POL.mode(conf.get('enforce'),k)       # one key of the enforce section (off / shadow / on; missing: the declared default)
# V0.11 stage 1, batch P58: the minimum-move policy (minmove.py, config "move_policy") and the tax profile (config "tax": profile), with the rules
# page's changes (state/move_policy_set.json, state/tax_set.json) applied over config.json at every start, as enforce_set.json
import minmove as MMV
import promote as PRM               # V0.11 stage 2, batch S2C (T1): the inventory of the trading rules
import twins as TW                  # V0.11 stage 2, batch S2E: the paper twins of the real-money modules (enforce.twins)
import proposals as PRP             # V0.11 stage 2, batch S2E: the one list of proposals
import goalcards as GLC, bandpid as BPD      # V0.11 stage 2, batch S2F: the goal cards with the glide's arithmetic, and the weight-0 forward log of B7.5-4h
import envelope as ENVL              # V0.11 stage 2, batch S2C (M9): the envelope around the core's target and the approvals of the real-money routes
import hvgate as HVG                # V0.11 stage 1, batch H61 (task 61): the harvest's R3 gate measured on paper, rule G1, the owner's proposals
for f_,sec_ in (('move_policy_set.json','move_policy'),('tax_set.json','tax')):
    try:
        for k_,x_ in (json.load(open(f'{HOME}/state/{f_}',encoding='utf-8')) or {}).items(): conf.setdefault(sec_,{})[k_]=x_.get('v')
    except Exception: pass
TRLM.set_hygiene(EN('hygiene'))      # V0.11 stage 1 (MB1B, X2): research runs: PREREG first, every run counted (trials.py; off = stage 0)
try: MGN.FROZEN_LIVE=FRZ('margin_live')
except Exception: pass
def frozen_view():
    """V0.06: what is frozen, why, and how to bring it back"""
    return dict(ok=True,items=[dict(key=k_,he=v_[0],why=v_[1],frozen=FRZ(k_)) for k_,v_ in FREEZE.items()],how='להפשרה: config.json, "freeze": {"<מפתח>": false}, והפעלה מחדש')
import tf28 as TF28, histstore as HST, candlex as CDX, costs as CST, measure as MSR, stamp as STM, gapaudit as GAP, lessons as LSN, learn28 as L28, unified as UNI     # 9.9.24: the 28 frames, the full history, measured percents, the gap audit, the error loop, the stamp, the unified snapshot
import viewcache as VCH                                                       # V0.11 stage 1, batch F3 (FB-11): the heavy views from a cache
import tlsfix as TLSF, liveness as LIV, loopseed as LSD, mergebuf as MGB, barcache as BCH, v7lab as VLB, tradeplan as TPL, constants as KST, arena as ARN, diversity as DIV, consensus as CNS, execlearn as XL, autoresearch as ARS
CNS.FAILED_ZERO=bool(ES('board_failed_zero',True))      # V0.06: a part whose record is clearly worse than a coin loses its floor weight
TLS_MODE=TLSF.install(bool(ES('tls_os_check')))     # 9.9.7: HTTPS certificates checked as the operating system does (see tlsfix.py), before any thread opens a connection
def migrate_995():
    """9.9.5, once per install (state/migr_995.json): data.onchain_live was false by default up to 9.9.4, and an upgrade keeps the user's
    config.json, so the old default would stay. The consistency check passed on the user's real cm_live (100% of 5,257 days) and the frozen
    file ended 2026-05-23, so from 9.9.5 the core reads the live on-chain data. A config.json that still has false is turned to true one
    time; a false you set again later stays (the record says it was done). engine_safety.onchain_default_migrate false: the file is not touched."""
    mf=f'{HOME}/state/migr_995.json'
    if os.path.exists(mf) or not ES('onchain_default_migrate'): return None
    if (CONFNOTE or {}).get('how')=='last_good': return None          # V0.11 (release check): the owner's file has a mistake: it is not written over; done at the first start that reads it
    r_=dict(t=dt.datetime.now(dt.timezone.utc).isoformat()[:19],changed=False,notified=False)
    try:
        d_=conf.get('data') if isinstance(conf.get('data'),dict) else None
        if d_ is not None and d_.get('onchain_live') is False:
            new_=json.loads(json.dumps(conf)); new_['data']['onchain_live']=True
            AIO.write_json(CFG,new_,fsync=True,indent=1); d_['onchain_live']=True; r_.update(changed=True,was=False)     # memory follows the file only once it is written
        # on (a fresh install, or an upgrade that added the key as true) but never checked here: the first use of the live data, also told once
        r_['first_on']=bool(r_['changed'] or (cfgv('data','onchain_live',True) and not os.path.exists(f'{HOME}/state/onchain_check.json')))
        os.makedirs(f'{HOME}/state',exist_ok=True); AIO.write_json(mf,r_,fsync=True)
    except Exception as e_:
        r_.update(error=f'{type(e_).__name__}: {e_}'[:200],changed=False); print('9.9.5 migration:',r_['error'])
    return r_
DQF=lambda k,d=True: cfgv('data',k,d)              # data-truth switches (stage 1)
RUL=lambda k,d=False: cfgv('rules',k,d)            # trading-rule switches of the engine (default off)
RSF=lambda sec: (conf.get('research_safety') or {}).get(sec) or {}      # 9.9.3 batch C4: the research and learning switches, one dict per module (default on)
S={'phase':'מתחיל','error':None,'ws':'לא מחובר','last_trade_time':None,'price':None,'data_until':None,'decision_time':None,'actions':[],'forecast':None,'market':None,'skill':None,'challenger':None,'value':None,'hold':None,'baseline':None,'exposure':None,'target':None,'cash':None,'btc':None,'integrity':None,'history':[],'live_score':None,'review':None,'quality':None,'analogs':None,'gaps':0,'v3':None,'d':None,'v4':None,'v5':None,'v6':None,'v7':None,'live_orders':None,'live_days':None,'selfcheck':None,'mtf':None,'v7s':None,'v6c':None,'learning_status':None,'v6d':None,'fill_audit':None,'lab':None,'research':None,'fee_info':None,'ranges':None,'plan':None,'scoreboard':None,'self_review':None,'corrections':None,'choices':None,'version':PKG,'combined':None,'predictions':None,'expect_live':None,'reconcile':None,'eth':None,'tests_hist':None,'swing':None,'s1':None,'v7v':None,'bands':None,'brain':None,'v7n':None}
L=threading.Lock(); live={}; LOT=threading.Lock(); lastp=[None]
# 9.9.4: heavy jobs at full size; the computer decides when and in which order (health.py, config.json "jobs")
JOBS=HLT.Heavy(HOME,log=lambda *a: log(*a),full_size=bool((conf.get('jobs') or {}).get('full_size',True)),aging=bool((conf.get('jobs') or {}).get('aging',True)),
               busy_fn=(lambda: money_busy()) if (conf.get('jobs') or {}).get('wait_money_path',True) else None); OTHERS={'list':[],'t':0}
HLT.configure(conf.get('jobs') or {})      # V0.11 stage 1, batch F3 (FB-13, FB-14): research never beside the money step, its CPU budget, the RAM guard (health.py)
def money_busy():
    """9.9.4: True while this bar's money path runs (from the start of the bar's work until the plans are delivered, at most 10 minutes)."""
    try: return bool(CYC.get('t0')) and CYC.get('money_s') is None and time.time()-float(CYC['t0'])<600
    except Exception: return False
SNAP=SN.Snapshots(HOME,budget_mb=float(conf.get('snapshot_budget_mb',1500))); TMC={'last':None,'t':0,'err':None}
tgq=queue.Queue(); TGD={'dropped':0}
C=[None]; REC=[None]; VER={'busy':False,'res':None}; X7={'lab':None,'sw':None,'fc':None,'states':None,'busy':False,'fcb':None,'fcb_t':0,'err':None}
LOGQ=collections.deque(maxlen=500); STARTED=time.time(); CUR={}
# V0.11 stage 2, batch S2D (B5): operations (slo, drills), data quality (dqmon), forward data (forward), privacy (privacy), security (security)
import privacy as PRVM, slo as SLOM, drills as DRL, dqmon as DQM, security as SEC, arenadata as ADT
try: SEC.ops_merge(HOME,conf)          # X7 S4: the credentials kept in secrets/ops.json win over config.json (in memory only). Whatever enforce.security says (fix round): where they are kept is not a check
except Exception: pass
PRVC={'sig':{},'v':frozenset(),'l':threading.RLock()}
def _prv_known():
    """the strings that may not stand in any text: the credentials in memory and the values of the key files. A file is read again as soon as its time or
    size changes (a key saved a second ago is masked in the next line); a file that cannot be read now keeps the values it had, and a value that was
    replaced stays masked until the bot closes. The files' values are only kept in memory."""
    try:
        for x_ in os.scandir(f'{HOME}/secrets'):
            if not x_.name.endswith('.json'): continue
            try:
                q_=os.stat(x_.path); g_=(q_.st_mtime_ns,q_.st_size)
                if PRVC['sig'].get(x_.name)==g_: continue
                with open(x_.path,encoding='utf-8') as f_: j_=json.load(f_)
                with PRVC['l']: PRVC['v']=PRVC['v']|{str(v_) for v_ in (j_.values() if isinstance(j_,dict) else []) if isinstance(v_,(str,int)) and not isinstance(v_,bool) and len(str(v_))>5}; PRVC['sig'][x_.name]=g_      # a file that failed is tried again at the next line
            except Exception: continue
    except Exception: pass
    return list(PRVC['v'])+[conf.get('telegram_token'),conf.get('telegram_chat_id'),(conf.get('ops') or {}).get('heartbeat_url')]
def _prv_amounts():
    """the balances of the accounts that hold (or copy) real money, as the executors last read them"""
    out_=[]
    for b_ in list((globals().get('ACCTS') or {}).values()):
        if (b_.st.get('mode') or 'off') not in ('live','shadow'): continue
        for x_ in (getattr(b_,'last_bal',None) or {}).values():
            if isinstance(x_,dict): out_+=[x_.get(k_) for k_ in ('total','free','hold')]
        out_+=[(b_.status or {}).get('equity'),b_.st.get('start_equity'),(b_.st.get('core') or {}).get('btc')]
    return out_
def _prv_books():
    """V0.11 S2D second fix round (X6): the accounts' own books in memory, for the last sweep of what leaves (privacy.Sweep). Read only"""
    out_=[]
    for b_ in list((globals().get('ACCTS') or {}).values()): out_.append(dict(st=b_.st,status=b_.status,last_bal=getattr(b_,'last_bal',None)))
    for m_ in list((globals().get('MARG') or {}).values()): out_.append(dict(st=m_.st,status=m_.status))
    return out_
def _prv_dirs():
    """V0.11 second fix round FIND (S2D-D7): the full paths of the other folders that the bot writes about (the installs it found, the one it continued, the weekly copy's
    folder, the folders that a halt of now names), so the cleaner knows a piece of one in a text that was cut inside it: a view shortens the reason of a halt for the page
    on this computer, and the export reads that view. From memory and one small file; read only"""
    r_=(globals().get('TWX') or {}).get('res') or {}; p_=f'{HOME}/state/continued.json'
    try:
        q_=os.stat(p_); g_=(q_.st_mtime_ns,q_.st_size)
        if PRVC.get('cont_sig')!=g_: PRVC['cont']=(json.load(open(p_,encoding='utf-8')) or {}).get('src'); PRVC['cont_sig']=g_
    except Exception: pass
    B_=[*list((globals().get('ACCTS') or {}).values()),globals().get('LVB'),*list((globals().get('MARG') or {}).values())]; H_=[h_ for b_ in B_ for h_ in list((getattr(b_,'st',None) or {}).get('halts') or []) if isinstance(h_,dict)]
    return [x_.get('folder') for x_ in r_.get('rows') or []]+list(r_.get('twins') or [])+[PRVC.get('cont'),(conf.get('backup') or {}).get('offsite_dir')]+[m_.group(0)+'x' for h_ in H_ for m_ in PRVM.PATHS.finditer(str(h_.get('reason')))]
PRV=PRVM.Privacy(HOME,known=_prv_known,amounts=_prv_amounts,price=lambda: S.get('price'),on=lambda: EN('privacy')!='off',books=_prv_books,folders=_prv_dirs)
TL.PRIVACY_ON=lambda: EN('privacy')!='off'
def log(*a):
    s_=PRV.line(dt.datetime.now().strftime('%H:%M:%S')+' '+' '.join(str(x) for x in a)); print(s_,flush=True); LOGQ.append(s_)      # V0.11 S2D (X6): every line, whatever it says about itself
    try:
        p_=f'{HOME}/state/engine.log'
        if os.path.exists(p_) and os.path.getsize(p_)>5e6: os.replace(p_,p_+'.1')
        with open(p_,'a',encoding='utf-8') as f_: f_.write(dt.date.today().isoformat()+' '+s_+'\n')
    except Exception: pass
import atomicio as AIO
if os.name=='nt' and (conf.get('engine_safety') or {}).get('replace_retry',True): AIO.install_replace_retry(True)   # 9.9.4: see atomicio.replace_retry
AIO.SAFE_LIST[0]=lambda: bool(ES('view_tmp_safe'))      # V0.11 stage 1 (FB-4): listings skip the temporary files of atomic writes (atomicio.list_files)
MIGR995=migrate_995()          # 9.9.5: the on-chain data on, once (see migrate_995)
def wjson(path,obj,**kw):
    """9.9.3 (audit I4): JSON written atomically and fsync'ed (engine_safety.fsync_writes; off = atomic replace without fsync)."""
    AIO.write_json(path,obj,fsync=bool(ES('fsync_writes')),**kw)
def rjson(path,default=None):
    """V0.06: a JSON file, or default when it is missing or unreadable"""
    try:
        with open(path,encoding='utf-8') as f_: return json.load(f_)
    except Exception: return default
def set_(**k):
    with L: S.update(k)
TGB=os.environ.get('BOT_TG_BASE','https://api.telegram.org').rstrip('/')        # 7.9: the tests point this at a local mock
def tg(t):
    if not (conf.get('telegram_token') and conf.get('telegram_chat_id')): return
    mx=int(ES('tg_queue_max',200) or 0)
    # 9.9.3 (stage 2.6): the queue is bounded; when Telegram is down for long, the oldest messages give way and are counted
    while mx>0 and tgq.qsize()>=mx:
        try: tgq.get_nowait(); TGD['dropped']+=1
        except queue.Empty: break
    tgq.put(t)
class TGMsg(str):
    """V0.11 F4 fix round: a message that is an outbox event (ob_id, set by alert()): the same text for every reader (tg, the queue, a test's
    stand-in); the queue skips it when the outbox already sent that event itself"""
def tg_send(t):
    d=json.dumps({'chat_id':conf['telegram_chat_id'],'text':PRV.report(t)}).encode(); r=urllib.request.Request(f"{TGB}/bot{conf['telegram_token']}/sendMessage",d,{'Content-Type':'application/json'}); urllib.request.urlopen(r,timeout=20).read()
def tg_loop():
    while True:
        t=tgq.get(); oid_=getattr(t,'ob_id',None); done_=getattr(t,'on_ok',None)
        try:
            if oid_ is not None and OB.sent_itself(oid_): continue        # V0.11 F4 fix round: the outbox sent this event itself (this queue was slower than QUEUED_S)
        except Exception: pass
        if TGD['dropped']:
            n_=TGD['dropped']; TGD['dropped']=0; t=f'({n_} הודעות קודמות לא נשלחו: טלגרם לא היה זמין והתור מלא)\n'+t
        for k_ in range(2 if ES('tg_retry') else 1):          # 9.9.3: one more try after 5 s
            try:
                tg_send(t)
                try: OB.delivered(t)            # V0.11 F4 (FB-15): a critical event the queue delivered leaves the outbox
                except Exception: pass
                if done_ is not None:           # V0.11 S2D fix round: and the lines of a summary leave the digest
                    try: done_()
                    except Exception: pass
                break
            except Exception as e:
                log('telegram failed:',type(e).__name__)
                if k_==0 and ES('tg_retry'): time.sleep(5)
def tg_now(t):
    """7.9: send one message now and say whether Telegram accepted it (the test-report button). The token is never returned."""
    if not (conf.get('telegram_token') and conf.get('telegram_chat_id')): return False,'טלגרם לא מוגדר ב-config.json'
    try:
        d=json.dumps({'chat_id':conf['telegram_chat_id'],'text':PRV.report(t)}).encode(); r=urllib.request.Request(f"{TGB}/bot{conf['telegram_token']}/sendMessage",d,{'Content-Type':'application/json'})
        o=json.loads(urllib.request.urlopen(r,timeout=20).read() or b'{}'); return bool(o.get('ok')),None if o.get('ok') else str(o.get('description') or 'נדחה')[:200]
    except Exception as e: return False,type(e).__name__
import outbox as OBX, re as RE_            # V0.11 stage 1, batch F4 (FB-15): the critical-event outbox
def tg_configured(): return bool(conf.get('telegram_token') and conf.get('telegram_chat_id'))
OB=OBX.Outbox(f'{HOME}/state/outbox.json',send=lambda t: tg_now(t),configured=tg_configured,log=lambda *a: log(*a)); OBW=threading.Event()
def slo_param(k):
    try: return POL.param(k,conf)
    except Exception: return SLOM.DEFAULTS[k]
SLOX=SLOM.Slo(f'{HOME}/state/slo_state.json',page=lambda k_,t_: alert(k_,t_,counted=True),tell=lambda t_: _digest_tell(t_),log=lambda *a: log(*a),param=slo_param)      # V0.11 S2D (X3)
def _page_count(kind,t):
    """V0.11 S2D (X3 (c)): a message that goes to the phone at once is counted against the year's six, by what it is about; what comes
    back is the line to add when it is over the budget or fired before with nobody acting on it ('' when there is none). It is sent in every case"""
    k_=str(kind); k_='money' if k_=='owner' else k_ if k_ in SLOM.PAGE else 'engine'
    if 'יציאה' in str(t) and ('לא יצאה' in str(t) or 'חסומה' in str(t)): k_='exit_blocked' if 'חסומה' in str(t) else 'exit_late'
    return SLOX.page(k_,k_+':'+RE_.sub(r'[\d.,:%$+-]+','',str(t))[:60],t,send=False).get('note') or ''
def _digest_tell(t):
    """V0.11 S2D fix round: the day's summary on the Telegram queue; its lines leave the digest when Telegram took it (tg_loop calls on_ok)"""
    m_=TGMsg(t); d_=SLOX.st['told'].get('digest'); m_.on_ok=lambda: SLOX.delivered(day=d_); tg(m_)
def alert(kind,t,counted=False):
    """V0.11 stage 1, batch F4 (FB-15, engine_safety.alert_outbox, default on): a critical event (a stop, an engine error, an integrity alarm,
    a real-money loss, dollars with no owner). It is kept in state/outbox.json until a channel delivers it, retried with a back-off, and every
    page shows it while no channel works (/api/bar 'alerts'); stage 0 put it on the bounded Telegram queue, which dropped it at once without
    Telegram and after two failed tries with it (and a restart lost the queue). The event still goes on that queue too when Telegram is
    configured (stage 0's message, at once); the queue's delivery takes it out of the outbox, and the outbox sends it itself only when the queue
    has not delivered it within OBX.QUEUED_S. Off: tg(t), stage 0."""
    nt_=''
    if not counted and EN('slo')!='off':
        try: nt_=_page_count(kind,t)
        except Exception: pass
    if not ES('alert_outbox',True): return tg(t+nt_)
    e_=None
    try: e_=OB.put(kind,t,queued=tg_configured(),note=nt_); OBW.set()          # S2D fix round: the outbox merges by the text without the note, and adds it when it sends
    except Exception: pass
    m_=t+nt_
    if (e_ or {}).get('id') is not None: m_=TGMsg(m_); m_.ob_id=e_['id']          # F4 fix round: the queue knows which outbox event it carries
    tg(m_)            # the stage-0 push as well (it goes nowhere without Telegram); the outbox retries it when the queue does not deliver it
if CFL.say(CONFNOTE): alert('engine',CFL.say(CONFNOTE))          # V0.11 (release check): the bot runs on the settings from before
def outbox_loop():
    """V0.11 F4 (FB-15): delivers the outbox: at once after a new event, else every 30 s (each event backs off on its own)"""
    w_=30.
    while True:
        OBW.wait(w_); OBW.clear()
        try:
            OB.ingest(f'{HOME}/state/outbox_in.jsonl'); OB.pump(limit=OBX.PUMP_MAX,gap=OBX.GAP_S)       # and what the guardian could not send (its own process)
            w_=2. if OB.configured() and OB.working() and OB.due_count() else 30.      # F4 fix round: a backlog goes out PUMP_MAX at a time, GAP_S apart
        except Exception: log('outbox',traceback.format_exc()[-300:]); w_=30.
import phone as PHN          # V0.11 stage 2, batch S2A (M3): /status and /kill from the owner's phone (enforce.phone, 'shadow' by default)
def phone_allow():
    """the chats the phone commands are taken from: config.json telegram_allow_chats, else the owner's own chat (telegram_chat_id)"""
    a_=conf.get('telegram_allow_chats')
    if isinstance(a_,list) and a_: return [str(x) for x in a_]
    return [str(conf.get('telegram_chat_id'))] if conf.get('telegram_chat_id') else []
TG_UPD=threading.Lock()      # V0.11 S2A fix round: one getUpdates at a time on the bot's token (Telegram answers 409 to a second one): the phone loop's long poll and the setup's chat discovery
PHONE_POLL_S=10              # the long poll's wait (the lock is held that long at most, so the setup's chat discovery waits no longer)
def phone_fetch(off_):
    if not conf.get('telegram_token'): return []
    with TG_UPD:
        try: o_=json.loads(urllib.request.urlopen(urllib.request.Request(f"{TGB}/bot{conf['telegram_token']}/getUpdates?offset={int(off_)}&timeout={PHONE_POLL_S}"),timeout=PHONE_POLL_S+10).read() or b'{}')
        except urllib.error.HTTPError as e_:
            if e_.code==409: raise PHN.Conflict()          # another program reads this bot's messages (a second install on the same bot): the phone waits, it does not fight for them
            raise
    return (o_.get('result') or []) if o_.get('ok') else []
def phone_reply(chat_,t_):
    """a reply is a priority event of the outbox (kept until delivered, before the rest)"""
    if ES('alert_outbox',True):
        try: OB.put('reply',str(t_)); OBW.set(); return
        except Exception: pass
    tg(str(t_))
def phone_status():
    L_=[]
    for n_,b_ in list(ACCTS.items()):
        try:
            sv_=b_.states_view(); gv_=b_.gate_view(); mv_=b_.monitors_view()
            hs_=', '.join(str(h_.get('kind')) for h_ in (b_.st.get('halts') or [])) or 'אין'; ps_=', '.join((b_.st.get('pauses') or {}).keys()) or 'אין'
            L_.append(f"{getattr(b_,'label',n_)}: {b_.st.get('mode')} · עצירות: {hs_} · השהיות: {ps_} · מצב מסחר (רישום בלבד): {sv_.get('he')}{(' ('+', '.join(sv_.get('causes') or [])+')') if sv_.get('causes') else ''}{' · הרישום ממתין לאישור שלך (כפתור משלו בדף השליטה)' if sv_.get('wait') else ''} · "
                      f"שער ({gv_.get('mode')}): {sum((gv_.get('would') or {}).values())} היה נדחה, {sum((gv_.get('deny') or {}).values())} נדחו · יציאות שלא יצאו בזמן: {mv_.get('pages') or 0}")
        except Exception as e_: L_.append(f'{n_}: לא נקרא ({type(e_).__name__})')
    return '📟 מצב הבוט\n'+('\n'.join(L_) if L_ else 'אין חשבונות')
def phone_kill(why_):
    """today's stop (STOPPED) on every real-money account: a manual halt that cancels the bot's orders (only the emergency sale and cancels go out)"""
    out_=[]; no_=[]; sv_=[]          # stopped; not stopped; stopped, but not saved
    for n_,b_ in list(ACCTS.items()):
        if b_.st.get('mode')!='live': continue
        try: b_.halt('manual',why_,cancel=True); out_.append(n_)
        except Exception as e_:          # V0.11 last look (RULES-3): the stop can be in force although its file could not be written (another program holds it): he is told what is so
            log('phone kill',n_,type(e_).__name__)
            if any(h_.get('kind')=='manual' for h_ in list(b_.st.get('halts') or [])): out_.append(n_); sv_.append(n_)
            else: no_.append(n_)
    end_=[]
    for n_ in out_:          # V0.11 last checks, second fix round (S2E-E1): his stop from the phone is his last word too, as the page's: after every account is stopped, and never in its way
        try: end_+=last_word(n_,act='halt')
        except Exception as e_: log('phone kill','last word',n_,type(e_).__name__)
    t_=(' העצירה נכשלה: '+', '.join(no_)+'. עצור מהדף, או באתר הבורסה.' if no_ else '')+(' העצירה לא נשמרה בקובץ: '+', '.join(sv_)+'. אם המחשב יופעל מחדש, עצור שוב.' if sv_ else '')
    return dict(ok=bool(out_),text=('העצירה הופעלה: '+', '.join(out_)+'. קניות הבוט מבוטלות; רק מכירת חירום וביטולים יוצאים. חידוש מהדף בלבד.'+(f' בקשות להעלאה שהמתינו ובוטלו: {len(end_)}.' if end_ else '')+t_) if out_ else t_.strip() or 'אין חשבון בכסף אמיתי לעצור')
PHONE=PHN.Phone(f'{HOME}/state/phone.json',mode=lambda: EN('phone'),allow=phone_allow,fetch=phone_fetch,reply=phone_reply,status_fn=phone_status,kill_fn=phone_kill,log=lambda *a: log(*a))
def ob_prio(): return EN('phone')!='off' or EN('slo')!='off'      # V0.11 S2D (X3 (c)): the priority order is part of the alert budget too
try: OB.prio=ob_prio()
except Exception: pass
def phone_tick():
    """one round of the phone loop; False when nothing may be polled: enforce.phone off, no token, or (S2A fix round) no chat on the list:
    nobody could be answered then, so the messages stay on Telegram's side and the setup card still finds the owner's chat there (polling
    confirmed them away, and two readers of one bot get 409)"""
    OB.prio=ob_prio()            # the minimal priority outbox: state changes, money alerts and replies first
    if EN('phone')=='off' or not conf.get('telegram_token') or not phone_allow(): return False
    PHONE.poll_once(); return True
def phone_loop():
    """V0.11 stage 2 (S2A): polls the owner's Telegram bot for /status and /kill (long poll); idle while phone_tick() says nothing may be polled"""
    while True:
        try:
            if not phone_tick(): time.sleep(30); continue
        except Exception: log('phone',traceback.format_exc()[-300:]); time.sleep(30)
        time.sleep(2)
TG_TOKEN_RE=RE_.compile(r'^\d{5,12}:[A-Za-z0-9_-]{30,64}$'); TG_CHAT_RE=RE_.compile(r'^(-?\d{3,20}|@[A-Za-z0-9_]{5,32})$')
def tg_find_chat(token):
    """V0.11 F4 (FB-15): the chat of the last message the owner sent to his bot (getUpdates), so the setup needs only the token and one
    message sent from the phone. Returns (chat_id, None) or (None, why). The token is never returned or logged."""
    try:
        # V0.11 S2A fix round: never beside the phone loop's own getUpdates on the same bot (TG_UPD); and since that loop confirms the messages
        # it reads, the owner's last message may be gone from Telegram's side: the loop keeps the chat of the last message it saw (24 hours).
        # Second fix round: while the phone reads this bot, only a chat already on its list (phone_allow) is taken, from a waiting message or from
        # the one the loop kept: anybody who knows the bot's name can write to it, and the alerts must never move to a stranger's chat. A new
        # chat is typed by hand. Third fix round: the list counts whenever it is not empty, also for a new token and with enforce.phone 'off' (the
        # chat that is set now is on it: it stays). An empty list (a first setup): as F4
        if not TG_UPD.acquire(timeout=PHONE_POLL_S+15): return None,'הבוט קורא עכשיו הודעות מהטלפון; נסה שוב בעוד רגע'
        try: o_=json.loads(urllib.request.urlopen(urllib.request.Request(f"{TGB}/bot{token}/getUpdates"),timeout=20).read() or b'{}')
        except urllib.error.HTTPError as e_:
            if e_.code==409: return None,'תוכנה אחרת קוראת עכשיו את ההודעות של הבוט הזה בטלגרם (התקנה נוספת של הבוט?). סגור אותה או הזן את מספר הצ׳אט ביד'
            raise
        finally: TG_UPD.release()
        if not o_.get('ok'): return None,str(o_.get('description') or 'נדחה')[:160]
        al_=set(phone_allow()); same_=bool(conf.get('telegram_token')) and str(conf.get('telegram_token'))==str(token)
        for u_ in reversed(o_.get('result') or []):
            ch_=(u_.get('message') or u_.get('channel_post') or {}).get('chat') or {}; c_=ch_.get('id')
            if c_ is not None and (not al_ or str(c_) in al_ or '@'+str(ch_.get('username') or '') in al_): return str(c_),None
        sn_=(PHONE.st.get('seen') or {}) if al_ and same_ and EN('phone')!='off' else {}
        if str(sn_.get('chat') or '') in al_ and time.time()-float(sn_.get('t') or 0)<86400: return str(sn_['chat']),None
        if al_: return None,'לא נמצאה הודעה מצ׳אט שברשימה: שלח הודעה מהטלפון שלך לבוט ונסה שוב, או הזן את מספר הצ׳אט ביד (הודעות מצ׳אטים אחרים לא נלקחות)'
        return None,'לא נמצאה הודעה: שלח הודעה כלשהי לבוט שלך בטלגרם ונסה שוב'
    except Exception as e_: return None,type(e_).__name__
def tg_setup(token,chat):
    """V0.11 F4 (FB-15): the control page's setup: checks the token's form, finds the chat when it is not given, saves both in config.json
    (atomically; the rest of the file as it was), uses them at once (no restart), sends a test message and delivers what waits in the outbox.
    The answer never carries the token."""
    token=str(token or '').strip(); chat=str(chat or '').strip()
    if not TG_TOKEN_RE.match(token): return dict(ok=False,error='הטוקן לא בצורה הנכונה (מספר, נקודתיים, ואחריהם כ-35 תווים; מקבלים אותו מ-BotFather בטלגרם)')
    if chat and not TG_CHAT_RE.match(chat): return dict(ok=False,error='מספר הצ׳אט לא בצורה הנכונה (מספר, או ריק כדי שהבוט ימצא אותו)')
    if not chat:
        chat,why_=tg_find_chat(token)
        if not chat: return dict(ok=False,error='מספר הצ׳אט לא נמצא: '+str(why_))
    p_=f'{HOME}/config.json'; c_=CFL.page(p_)
    if not isinstance(c_,dict): return dict(ok=False,error='config.json לא נקרא, יש בו טעות; לא נשמר דבר. תקן את הקובץ, הפעל את הבוט מחדש ונסה שוב')
    old_=(conf.get('telegram_token'),conf.get('telegram_chat_id'))
    ops_=SEC.ops_load(HOME); sec_=EN('security')!='off' or bool(ops_)          # V0.11 S2D (X7 S4): kept in secrets/ops.json, and config.json no longer holds them; fix round: also with the checks off, once that file holds them (it is always read, and wins)
    c_['telegram_token']='' if sec_ else token; c_['telegram_chat_id']='' if sec_ else chat
    try:
        if sec_: SEC.ops_save(HOME,dict(telegram_token=token,telegram_chat_id=chat))
        AIO.write_json(p_,c_,fsync=True,indent=1); CFL.fresh(p_,f'{HOME}/{CFL.KEEP}')
    except Exception as e_: return dict(ok=False,error=f'config.json לא נכתב ({type(e_).__name__}); לא נשמר דבר')
    conf['telegram_token']=token; conf['telegram_chat_id']=chat
    ok_,er_=tg_now('✅ בוט הביטקוין: ההתראות לטלפון הוגדרו. מעכשיו עצירות, תקלות, התראות שלמות והפסדים בכסף אמיתי יגיעו לכאן.')
    if ES('alert_outbox',True): OB.mark(ok_,er_)
    if not ok_:
        conf['telegram_token'],conf['telegram_chat_id']=old_; c_['telegram_token']=old_[0] or ''; c_['telegram_chat_id']=old_[1] or ''
        try:
            if sec_: SEC.ops_save(HOME,dict(telegram_token=ops_.get('telegram_token'),telegram_chat_id=ops_.get('telegram_chat_id')))
            if ops_.get('telegram_token'): c_['telegram_token']=c_['telegram_chat_id']=''
            AIO.write_json(p_,c_,fsync=True,indent=1); CFL.fresh(p_,f'{HOME}/{CFL.KEEP}')
        except Exception: pass
        return dict(ok=False,error='הודעת הבדיקה לא נשלחה ('+str(er_)+'); ההגדרה הקודמת נשארה')
    n_=OB.pump(force=True,limit=OBX.FORCE_MAX) if ES('alert_outbox',True) else 0      # F4 fix round: FORCE_MAX in this request; the rest by the loop, paced
    l_=len(OB.st['unsent']) if ES('alert_outbox',True) else 0
    if l_: OBW.set()
    log('telegram set up from the control page; outbox delivered',n_); return dict(ok=True,chat_set=True,delivered=n_,left=l_,note='נשלחה הודעת בדיקה'+(f' ו-{n_} התראות שחיכו' if n_ else '')+(f'; עוד {l_} יישלחו בדקות הקרובות, אחת בשנייה' if l_ else ''))
def alerts_view():
    """V0.11 F4 (FB-15): the readiness card of the control page: the channel, the outbox and the last test; and (FB-17) the backups"""
    if ES('alert_outbox',True):              # F4 fix round: off = stage 0 (the guardian's file is not read)
        try: OB.ingest(f'{HOME}/state/outbox_in.jsonl')       # what the guardian could not send
        except Exception: pass
    v_=OB.view(); bk_=None; up_=None
    try: bk_=TL.backup_status(HOME)
    except Exception: pass
    try: up_=UPG.upgrade_status(HOME)          # V0.11 F4 (FB-18): the last upgrade and the way back (ROLLBACK.cmd)
    except Exception: pass
    return dict(ok=True,on=bool(ES('alert_outbox',True)),telegram=tg_configured(),outbox=v_,banner=OB.banner() if ES('alert_outbox',True) else None,backup=bk_,upgrade=up_,
                how=['בטלגרם: פתח שיחה עם BotFather, שלח /newbot ובחר שם; תקבל טוקן.','שלח הודעה כלשהי לבוט החדש שלך (כדי שהבוט ימצא את מספר הצ׳אט).','הדבק כאן את הטוקן ולחץ "שמור ובדוק". מספר הצ׳אט נמצא לבד.'])
A=Aware(HOME,notify=tg); FA=FillAudit(HOME)
def live_notify(t):
    tg(t)
    try: A.ev('live',t,True,60)
    except Exception: pass
def _live_critical(kind,t):
    """V0.11 F4 (FB-15): an executor's critical push (livebot._event: a halt, a loss cap, dollars with no owner, the money path failing) goes
    to the outbox and to the awareness events; with engine_safety.alert_outbox off it is the plain push (live_notify), as stage 0"""
    if not ES('alert_outbox',True): return live_notify(t)
    alert(kind,t)
    try: A.ev('live',t,True,60)
    except Exception: pass
live_notify.critical=_live_critical
def _breach(who_,cause_,t):
    """V0.11 S2D fix round (X3 (b)): an integrity breach (livebot.INTEGRITY) ends the error budget at once, in the shadow record too: what raises risk
    is (or would be) frozen until the owner's click on the control page. It stops no order"""
    if EN('slo')!='off': SLOX.integrity(f'{cause_}:{who_}',f'{LV.INTEGRITY.get(cause_,cause_)} ({who_}): {t}')
live_notify.breach=lambda cause_,t: _breach('main',cause_,t)
live_notify.digest=lambda key_,t_: SLOX.note('live',key_,t_) if EN('slo')!='off' else None      # V0.11 S2D (X3): what waits for the day's summary
# ---------- data ----------
def geturl(u,p=None):
    r=urllib.request.Request(u,headers={'User-Agent':'btc-paper-bot','Accept':'application/json'}); return urllib.request.urlopen(r,timeout=60).read()
def ensure_files():
    h=[f for f in os.listdir(f'{HOME}/data/historical') if f.endswith('.csv.gz')]; u=[f for f in os.listdir(f'{HOME}/data/updates') if 'latest' in f]
    if h and u: return
    set_(phase='מוריד היסטוריה (פעם אחת, כ-150MB)')
    RAW='https://raw.githubusercontent.com/ff137/bitstamp-btcusd-minute-data/main/'
    for sub,name,cond in [('data/historical','btcusd_bitstamp_1min_2012-2025.csv.gz',lambda n:n.endswith('.csv.gz')),('data/updates','btcusd_bitstamp_1min_latest.csv',lambda n:'latest' in n and n.endswith('.csv'))]:
        tmp=f'{HOME}/{sub}/{name}.part'
        try:
            url=RAW+f'{sub}/{name}'; urllib.request.urlopen(urllib.request.Request(url,method='HEAD',headers={'User-Agent':'btc-paper-bot'}),timeout=60)
        except Exception:
            # the data repository may have renamed its yearly file; ask GitHub for the current name
            li=json.loads(geturl(f'{GH}/{sub}')); it=sorted([x for x in li if cond(x['name'])],key=lambda x:x['name'])[-1]; url=it['download_url']; name=it['name']; tmp=f'{HOME}/{sub}/{name}.part'
        log('downloading',name)
        with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'btc-paper-bot'}),timeout=120) as r,open(tmp,'wb') as f: shutil.copyfileobj(r,f,1<<20)
        os.replace(tmp,f'{HOME}/{sub}/{name}')
def frozen_bad():
    """9.9.3 (audit I6): the frozen files that do not match frozen/SHA256 (a missing signature file or file counts as not matching)."""
    bad=[]
    try:
        for l in open(f'{HOME}/frozen/SHA256',encoding='utf-8'):
            if not l.strip(): continue
            h,f=l.split(None,1); f=f.strip()
            try: ok_=hashlib.sha256(open(f'{HOME}/{f}','rb').read()).hexdigest()==h
            except OSError: ok_=False
            if not ok_: bad.append(f)
    except OSError: bad.append('frozen/SHA256')
    return bad
def verify():
    b_=frozen_bad()
    if b_: raise SystemExit(f'Frozen file changed: {b_[0]}')
CLK={'offset_s':None,'t':None,'samples':[],'n':0}
def clock_sample(date_hdr,t0,t1):
    """9.9.3 (audit D6, stage 1.5): one measurement of this computer's clock against the server's HTTP Date header (whole seconds, so the
    middle of that second is taken). A slow answer (over 5 s) is no measurement. The offset shown is the median of the last 5:
    positive = this computer's clock is behind, negative = ahead."""
    try:
        import email.utils as _eu; srv=_eu.parsedate_to_datetime(date_hdr).timestamp()+.5
    except Exception: return None
    if t1-t0>5: return None
    off=srv-(t0+t1)/2; CLK['samples']=(CLK['samples']+[off])[-5:]; CLK['offset_s']=round(float(np.median(CLK['samples'])),1); CLK['t']=time.time(); CLK['n']+=1
    return off
def clock_offset():
    """The measured offset in seconds, or None when there is no recent measurement (older than 2 hours, or never)."""
    return CLK['offset_s'] if CLK.get('t') and time.time()-CLK['t']<7200 else None
def clock_now():
    # 9.9.3 (stage 1.5): the bar clock follows the server: with a clock 25 s ahead the bar was decided on a minute not yet complete
    o_=clock_offset() if DQF('clock_correct_bar') else None
    return time.time()+(o_ if o_ is not None and abs(o_)<3600 else 0.)
def geturl_h(u):
    """geturl, and the answer's Date header measures the clock (data.clock_check)."""
    r=urllib.request.Request(u,headers={'User-Agent':'btc-paper-bot','Accept':'application/json'}); t0=time.time()
    with urllib.request.urlopen(r,timeout=60) as resp: b=resp.read(); hd=resp.headers.get('Date'); t1=time.time()
    if hd and DQF('clock_check'): clock_sample(hd,t0,t1)
    return b
def rest_ohlc(start=None,limit=1000):
    q=f'{REST}?step=60&limit={limit}&exclude_current_candle=true'+(f'&start={start}' if start else '')
    j=json.loads(geturl_h(q)); rows=j.get('data',{}).get('ohlc',[]); 
    return [(int(x['timestamp']),float(x['open']),float(x['high']),float(x['low']),float(x['close']),float(x['volume'])) for x in rows]
def put(rows):
    with LOT:
        for r in rows: live[r[0]]=r
def backfill(from_ts):
    t=from_ts; n=0
    while True:
        rows=rest_ohlc(start=t)
        rows=[r for r in rows if r[0]>=t]
        if not rows: break
        put(rows); n+=len(rows); t=rows[-1][0]+60
        if len(rows)<1000: break
        time.sleep(.2)
    return n
FILLF=f'{HOME}/state/filled.json'
def live_holes(lo,hi):
    """The runs of missing minutes in the live window [lo, hi] (epoch seconds, minute stamps): [(first, last), ...]."""
    lo=lo-lo%60; hi=hi-hi%60
    with LOT: have=set(k for k in live if lo<=k<=hi)
    out=[]; a=None
    for t in range(lo,hi+60,60):
        if t not in have:
            if a is None: a=t
        elif a is not None: out.append((a,t-60)); a=None
    if a is not None: out.append((a,hi))
    return out
def fill_gaps(lo,hi,max_calls=None):
    """9.9.3 (audit D3, stage 1.3): every hole of the live window is asked from Bitstamp REST at start (9.9.1/9.9.2 filled only from the
    newest live minute on, so a hole in the middle stayed and became flat candles). Each filled run is written to state/filled.json with
    the source 'rest' (the 'filled' marker); minutes REST does not have stay missing and are counted."""
    max_calls=int(max_calls or DQF('gap_backfill_max_calls',300) or 300); runs=live_holes(lo,hi); calls=0; got=0; marks=[]
    try: empty={(int(x[0]),int(x[1])) for x in (json.load(open(FILLF,encoding='utf-8')).get('runs') or []) if int(x[2])==0}      # REST had nothing there last time
    except Exception: empty=set()
    for a,b in runs:
        t=a; n=0
        if (a,b) in empty: marks.append([int(a),int(b),0,'rest-empty']); continue
        while t<=b and calls<max_calls:
            rows=rest_ohlc(start=t); calls+=1; rows=[r for r in rows if t<=r[0]<=b]
            if not rows: break
            put(rows); n+=len(rows); t=rows[-1][0]+60
            time.sleep(.2)
        got+=n; marks.append([int(a),int(b),int(n),'rest'])
    still=sum((b-a)//60+1 for a,b in live_holes(lo,hi)) if runs else 0
    o=dict(t=dt.datetime.now(dt.timezone.utc).isoformat()[:19],window=[int(lo),int(hi)],holes=len(runs),minutes=int(sum((b-a)//60+1 for a,b in runs)),filled=int(got),still_missing=int(still),calls=calls,runs=marks[-200:])
    try:
        old=json.load(open(FILLF,encoding='utf-8')) if os.path.exists(FILLF) else {}
        o['history']=((old.get('history') or [])+[{k_:o[k_] for k_ in ('t','holes','minutes','filled','still_missing')}])[-50:]
        wjson(FILLF,o)
    except Exception: pass
    return o
def persist():
    with LOT: rows=sorted(live.values())
    tmp=LIVE+'.tmp'; pd.DataFrame(rows,columns=['timestamp','open','high','low','close','volume']).to_csv(tmp,index=False); os.replace(tmp,LIVE)
WSO={'down_since':None,'told':False,'reconnects':0}
def ws_down(why):
    """9.9.3 (stage 2.6): one Telegram message per outage of the live price (9.9.1/9.9.2 sent one on every failed reconnect)."""
    if not ES('ws_coalesce'): tg('⚠️ החיבור למחיר החי נותק. מנסה להתחבר שוב.'); return
    if WSO['down_since'] is None: WSO['down_since']=time.time()
    WSO['reconnects']+=1
    if not WSO['told'] and time.time()-WSO['down_since']>=float(ES('ws_down_alert_s',60) or 0):
        WSO['told']=True; tg(f'⚠️ החיבור למחיר החי נותק ({why}). מנסה להתחבר שוב; הודעה אחת תישלח כשיחזור.')
def ws_up():
    if WSO['down_since'] is not None and WSO['told']:
        tg(f"✅ המחיר החי חזר אחרי {(time.time()-WSO['down_since'])/60:.0f} דקות ({WSO['reconnects']} ניסיונות חיבור)")
    WSO.update(down_since=None,told=False,reconnects=0)
async def ws_loop():
    backoff=1; cur={}; mins={}
    while True:
        try:
            async with websockets.connect(WS,ping_interval=20,ping_timeout=20,open_timeout=20) as w:
                
                for ch_ in ('live_trades_btcusd','order_book_btcusd'): await w.send(json.dumps({'event':'bts:subscribe','data':{'channel':ch_}}))
                set_(ws='מחובר',quality=None); log('websocket connected'); backoff=1; ws_up()
                async for raw in w:
                    m=json.loads(raw); ev=m.get('event')
                    if ev=='bts:request_reconnect': raise ConnectionError('server asked to reconnect')
                    if ev=='data' and str(m.get('channel','')).startswith('order_book'):
                        db_=m.get('data') or {}; A.on_book(db_.get('bids') or [],db_.get('asks') or []); FA.on_book(db_.get('bids') or [],db_.get('asks') or [])
                        if REC[0] is not None:
                            try: REC[0].on_book('bitstamp',db_.get('bids') or [],db_.get('asks') or [],ts=(int(db_['microtimestamp'])/1e6 if db_.get('microtimestamp') else None))
                            except Exception: pass
                        continue
                    if ev!='trade': continue
                    d=m['data']; p=float(d['price']); a=float(d['amount']); ts=int(float(d.get('timestamp') or int(d['microtimestamp'])/1e6))
                    mi=ts-ts%60; lastp[0]=(p,ts); A.on_trade(p,a,int(d.get('type',0))); FA.on_trade(p,a)
                    if REC[0] is not None:
                        try: REC[0].on_trade('bitstamp',int(d['microtimestamp'])/1e6 if d.get('microtimestamp') else float(ts),p,a,1 if int(d.get('type',0))==0 else -1)
                        except Exception: pass
                    with L: S['price']=p; S['last_trade_time']=ts; S['last_trade_rx']=time.time()     # 9.9.2: when this computer received it, for the freshness check
                    if DQF('ws_minute_merge'):
                        # 9.9.3 (audit D5, stage 1.4): every recent minute keeps its own candle, so a late trade for an earlier minute updates
                        # that minute (high, low, volume; open/close by trade time) instead of starting it again with this one trade
                        tsu=int(d['microtimestamp'])/1e6 if d.get('microtimestamp') else float(ts); c_=mins.get(mi)
                        if c_ is None:
                            with LOT: known_=mi in live
                            if known_ and mins and mi<max(mins): continue          # an older minute that REST (or an earlier run) already wrote
                            c_=mins[mi]=dict(o=p,h=p,l=p,c=p,v=0.,t0=tsu,t1=tsu)
                        c_['h']=max(c_['h'],p); c_['l']=min(c_['l'],p); c_['v']+=a
                        if tsu<c_['t0']: c_['o']=p; c_['t0']=tsu
                        if tsu>=c_['t1']: c_['c']=p; c_['t1']=tsu
                        put([(mi,c_['o'],c_['h'],c_['l'],c_['c'],c_['v'])])
                        if len(mins)>12:
                            for k_ in sorted(mins)[:-10]: mins.pop(k_,None)
                        continue
                    if not cur or cur['t']!=mi:
                        cur={'t':mi,'o':p,'h':p,'l':p,'c':p,'v':a}
                    else: cur['h']=max(cur['h'],p);cur['l']=min(cur['l'],p);cur['c']=p;cur['v']+=a
                    put([(cur['t'],cur['o'],cur['h'],cur['l'],cur['c'],cur['v'])])
        except asyncio.CancelledError: raise
        except Exception as e:
            set_(ws=f'מנותק, מתחבר שוב ({type(e).__name__})'); log('websocket:',type(e).__name__)
            ws_down(type(e).__name__)
            await asyncio.sleep(backoff); backoff=min(60,backoff*2)
def ws_thread(): asyncio.run(ws_loop())
# ---------- frozen logic wiring: same calls as the frozen run, mode D ----------
# 9.9.3 (audit I6, stage 2.3): the signatures are checked BEFORE the frozen files run (9.9.1/9.9.2 executed them at import and checked
# only later, in mainloop). A mismatch stops here with exit code 7: nothing of the changed code runs and no account starts trading.
_FB=frozen_bad()
if _FB:
    print('FROZEN FILES DO NOT MATCH frozen/SHA256:',', '.join(_FB),'- the bot does not start. Extract the package ZIP again.',flush=True)
    try: os.makedirs(f'{HOME}/state',exist_ok=True); open(f'{HOME}/state/frozen_mismatch.txt','w',encoding='utf-8').write(time.strftime('%Y-%m-%d %H:%M:%S ')+', '.join(_FB)+'\n')
    except Exception: pass
    sys.exit(7)
spec=importlib.util.spec_from_file_location('frozen',f'{HOME}/frozen/reverse_bot_v2.py'); M=importlib.util.module_from_spec(spec); spec.loader.exec_module(M)
spec3=importlib.util.spec_from_file_location('frozen3',f'{HOME}/frozen/reverse_bot_v3.py'); V=importlib.util.module_from_spec(spec3); spec3.loader.exec_module(V)
spec4=importlib.util.spec_from_file_location('frozen4',f'{HOME}/frozen/reverse_bot_v4.py'); W4=importlib.util.module_from_spec(spec4); spec4.loader.exec_module(W4)
spec5=importlib.util.spec_from_file_location('frozen5',f'{HOME}/frozen/reverse_bot_v5.py'); W5=importlib.util.module_from_spec(spec5); spec5.loader.exec_module(W5)
spec6=importlib.util.spec_from_file_location('frozen6',f'{HOME}/frozen/reverse_bot_v6.py'); W6=importlib.util.module_from_spec(spec6); spec6.loader.exec_module(W6)
spec7=importlib.util.spec_from_file_location('frozen7',f'{HOME}/frozen/reverse_bot_v7.py'); W7=importlib.util.module_from_spec(spec7); spec7.loader.exec_module(W7)
try: SIMVT=V8.make_vt(W7)
except Exception: SIMVT=None
if not os.path.exists(f'{HOME}/state/v7v_nointerest.txt'):
    # 6.9: the V8 candidate restarts without interest (its ledger from 6.8 had interest, so its amounts would not match)
    for f_ in ('ledger_v7v.csv','baseline_v7v.json','history_v7v.csv'):
        try: os.remove(f'{HOME}/state/{f_}')
        except OSError: pass
    os.makedirs(f'{HOME}/state',exist_ok=True); open(f'{HOME}/state/v7v_nointerest.txt','w').write('restarted without interest at 6.9')
FUNDX=f'{HOME}/data/collect/funding_binance.csv'
def choose_mean3q(T,a,min_trips):
    """9.9.3 rule B2 (rules.bid_choice_mean3q, default off: it FAILED its pre-registered test, PREREG_rules_v993.md): the range-buy setting
    of a quarter by the mean of each setting's score at this quarter start and the two before it, in place of the frozen Z.choose (the score
    at this quarter start only). Eligibility (min_trips closed before a), 'score > 0, else no range buy' and the order of the settings
    (the first maximum wins) as Z.choose. The same chooser as the test's (rules993/s3_rules.py choose_b2)."""
    qs=(a,a-pd.DateOffset(months=3),a-pd.DateOffset(months=6)); best=None; bv=0.; board=[]
    for g,x in T.items():
        y=x[x.t<a]
        if len(y)<min_trips: continue
        s_=float(np.mean([float(np.log1p(x.ret[x.t<q]).sum()) for q in qs])); board.append((g,len(y),s_))
        if s_>bv: bv=s_; best=g
    return best,bv,board
RT_HOOKS={'b2':False}
def make_rt(W7_):
    # 7.0 real-money twin: the frozen V7 simulate with one change, the range buy is allowed only on bars the funding gate allows
    src=inspect.getsource(W7_.simulate); a='okb = (E5 >= 0.) & (E5 <= 1.01) & ok;'
    if src.count(a)!=1: raise RuntimeError('frozen V7 source changed; real-money twin disabled')
    src=src.replace('def simulate(','def simulate_rt(_ALLOW, ',1).replace(a,'okb = (E5 >= 0.) & (E5 <= 1.01) & ok & _ALLOW;',1)
    # 9.9.3 (rule B2, off by default): the quarter's chooser is looked up on each call, so rules.bid_choice_mean3q off calls the frozen
    # Z.choose itself (the twin is unchanged). If the frozen line is not found, B2 is not available and the twin is still built.
    c_="g, sc, _ = Z.choose(T, a, Z.CONFIG['min_trips'])"
    RT_HOOKS['b2']=src.count(c_)==1
    if RT_HOOKS['b2']: src=src.replace(c_,"g, sc, _ = (choose_mean3q if _RT_B2() else Z.choose)(T, a, Z.CONFIG['min_trips'])",1)
    ns=dict(W7_.__dict__); ns.update(choose_mean3q=choose_mean3q,_RT_B2=lambda: bool(RUL('bid_choice_mean3q',False)))
    exec(compile(src,'simulate_rt','exec'),ns); return ns['simulate_rt']
SIMRT_ERR=[None]
try: SIMRT=make_rt(W7)
except Exception as e_:
    SIMRT=None; SIMRT_ERR[0]=f'{type(e_).__name__}: {e_}'[:200]; print('real-money twin disabled:',e_)
    if ES('simrt_money_fail',True):               # V0.11 (S0-16): said once at the start (each bar with an account that trades is then a money-path failure)
        try: alert('money','⚠️ התאום לכסף האמיתי (SIMRT) לא נטען בהפעלה: אין תוכניות לכסף האמיתי עד שהבוט יופעל מחדש. '+SIMRT_ERR[0][:150])
        except Exception: pass
def funding_gate(fu,index):
    # round 7: the range buy is skipped on day D when day D-1's funding was at or above its trailing 365-day median (120 days minimum)
    f_=fu.copy(); f_.index=pd.DatetimeIndex(f_.index).normalize(); f_=f_[~f_.index.duplicated(keep='last')].sort_index()
    med=f_.rolling(365,min_periods=120).median(); high=(f_>=med).where(med.notna()); gd=high.shift(1,freq='D')
    return ~(gd.reindex(index.floor('D')).values==1.), gd, f_, med
PINF_RT=f'{HOME}/state/pinned_funding_rt.csv'
RTL=threading.RLock()
def rt_exchange(fee):
    """9.9.3 (audit Q12): the real-money twin's fee table entry. 9.9.1/9.9.2 wrote one shared entry W7/W6.EXCHANGES['cexlive'] from each
    account's fees while other threads (another account's plan, the missed-opportunity audit) were simulating with it, so a twin could
    be computed at another account's fees. Now each fee pair has its own entry, written once under a lock and never changed after."""
    fp=dict(fm=float(fee[0]),ft=float(fee[1]),slip=.0005); key=(fp['fm'],fp['ft'])
    if not ES('rt_lock'):
        W7.EXCHANGES['cexlive']=fp; W6.EXCHANGES['cexlive']=fp; return 'cexlive',fp,key
    nm=f'cexlive_{fp["fm"]:.6g}_{fp["ft"]:.6g}'
    with RTL:
        if W7.EXCHANGES.get(nm)!=fp: W7.EXCHANGES[nm]=fp
        if W6.EXCHANGES.get(nm)!=fp: W6.EXCHANGES[nm]=fp
    return nm,fp,key
def rt_trips(pr,I_,F,nm,key):
    """9.9.3 (audit Q12): the twin's candidate trips, cached per fee pair (9.9.1/9.9.2 kept one slot, so two accounts with different fees
    replayed the whole history again on every bar, and a thread could read the other account's trips)."""
    if not ES('rt_lock'):
        if pr.get('rt_trips_key')!=key: pr['rt_trips']=W6.replay(W6.Z.Prep(I_,F),nm); pr['rt_trips_key']=key
        return pr['rt_trips']
    with RTL:
        d_=pr.setdefault('rt_trips_d',{})
        if key not in d_: d_[key]=W6.replay(W6.Z.Prep(I_,F),nm)
        pr['rt_trips']=d_[key]; pr['rt_trips_key']=key
        return d_[key]
FCN={'mt':None,'c':None}
def funding_counts(path=None):
    """9.9.3 (stage 1.2): how many funding events (8-hour payments) the collector has for each UTC day."""
    path=path or FUNDX
    try: mt=os.path.getmtime(path)
    except OSError: return pd.Series(dtype=float)
    if FCN['mt']==(path,mt) and FCN['c'] is not None: return FCN['c']
    try:
        d=pd.read_csv(path); t=pd.DatetimeIndex(pd.to_datetime(d.t,unit='ms',utc=True)); c=pd.Series(1.,index=t).groupby(t.floor('D')).sum()
    except Exception: c=pd.Series(dtype=float)
    FCN.update(mt=(path,mt),c=c); return c
def funding_day_ok(ix,now=None):
    """A day's funding may be pinned once its 3 events are in, or (partial) after 12:00 UTC of the next day. A day with no event is unknown."""
    now=now if now is not None else pd.Timestamp.now(tz='UTC'); c=funding_counts().reindex(ix).fillna(0.).values
    return (c>=3)|((c>=1)&(np.asarray(now>=ix+pd.Timedelta(days=1,hours=12))))
def pinned_funding(s,path,start):
    # 9.9.3 (audit D2): a missing or partial day is unknown, not 0, and is not pinned until it is complete (see funding_day_ok)
    if not DQF('funding_pin_complete'): return pinned(s,path,start,False)
    return pinned(s,path,start,False,complete=funding_day_ok)
def funding_known(f_,med,day):
    """Is the funding of this day known (in the series) and its 365-day median computed?"""
    try: return bool(day in f_.index and f_[day]==f_[day] and day in med.index and med[day]==med[day])
    except Exception: return False
def funding_fallback_day(day):
    """V0.06 (data.funding_fallback): one day's funding from the other venues the collector already keeps (data/collect/funding_bybit.csv
    and funding_okx.csv: per 8 h; funding_deribit.csv: per hour), each summed over the UTC day when the day is complete (3 events of 8 h,
    or 20 hourly rows), then their median. At least 2 venues, else None (the gate stays closed, as before)."""
    d0=pd.Timestamp(day).tz_localize('UTC') if pd.Timestamp(day).tzinfo is None else pd.Timestamp(day); d1=d0+pd.Timedelta(days=1); vals=[]
    for nm_,need_ in (('bybit',3),('okx',3),('deribit',20)):
        p_=f'{HOME}/data/collect/funding_{nm_}.csv'
        try:
            x_=pd.read_csv(p_); t_=pd.to_datetime(x_.t.astype('int64'),unit='ms',utc=True); k_=(t_>=d0)&(t_<d1)
            if int(k_.sum())>=need_: vals.append(float(pd.to_numeric(x_.rate[k_],errors='coerce').sum()))
        except Exception: pass
    return dict(value=float(np.median(vals)),n=len(vals)) if len(vals)>=2 else None
def funding_unknown_note(day,fb_,med_):
    """V0.06: every day the range buy's gate met an unknown Binance funding, and whether the other venues decided it (state/funding_gate.json)"""
    p_=f'{HOME}/state/funding_gate.json'; G_=rjson(p_,{}) or {}; k_=str(pd.Timestamp(day).date())
    if k_ in G_: return
    G_[k_]=dict(fallback=None if fb_ is None else round(fb_['value'],8),venues=None if fb_ is None else fb_['n'],median=None if med_ is None else round(med_,8),
               closed=bool(fb_ is None or med_ is None or fb_['value']>=med_),closed_only_unknown=bool(fb_ is None or med_ is None))
    try: wjson(p_,dict(sorted(G_.items())[-400:]))
    except Exception: pass
def decide_rt(m,pr,I_,F,start,capital,short=0.,roll=0.,pcost=.001,bot=None):
    bot=bot or LVB; fee=(bot.st.get('fees') or [.0025,.0025]) if bot else [.0025,.0025]; nm,fp,key=rt_exchange(fee); trips=rt_trips(pr,I_,F,nm,key)
    fu=pinned_funding(W7.load_funding(collected=FUNDX),PINF_RT,start[:10]); allow,gd,f_,med=funding_gate(fu,I_['b5'].index)
    y_=pd.Timestamp.now(tz='UTC').normalize()-pd.Timedelta(days=1); unk=None
    if DQF('funding_unknown_closes_gate') and not funding_known(f_,med,y_):
        # 9.9.3 (stage 1.2): yesterday's funding unknown (missing, partial, or no median yet): the range buy of today stays closed.
        # Only today's bars change; every past day keeps the gate it had, so the twin's history is the same.
        bix=I_['b5'].index; td=np.asarray(bix.floor('D')>=y_+pd.Timedelta(days=1))
        unk='המימון של אתמול לא ידוע (חסר, חלקי או בלי חציון), ולכן קניית הטווח סגורה היום'
        fb_=funding_fallback_day(y_) if cfgv('data','funding_fallback',True) else None
        mv_=None if y_ not in med.index or med[y_]!=med[y_] else float(med[y_])
        if fb_ is not None and mv_ is not None:           # V0.06: Binance's day is missing: the median of Bybit, OKX and Deribit for the same day decides
            unk=f"המימון של Binance לאתמול חסר; לפי החציון של {fb_['n']} בורסות אחרות ({fb_['value']*100:.4f}%) מול החציון השנתי ({mv_*100:.4f}%)"
            if fb_['value']>=mv_ and td.any(): allow=np.array(allow,dtype=bool,copy=True); allow[td]=False
        elif td.any(): allow=np.array(allow,dtype=bool,copy=True); allow[td]=False
        funding_unknown_note(y_,fb_,mv_)
    rf=pd.Series([0.],index=[pd.Timestamp('2010-01-01',tz='UTC')])
    fs=pd.Series(-roll,index=pd.DatetimeIndex(I_['idx'])-pd.Timedelta(days=1)) if short>0 else fu
    r=SIMRT(allow,I_,start=start,capital=capital,F=F,trips=trips,rf=rf,exchange=nm,funding=fs,short=short,perp_cost=pcost)
    r['gate']=dict(high_yesterday=None if gd.dropna().empty else bool(gd.reindex([y_+pd.Timedelta(days=1)]).iloc[0]==1.) if (y_+pd.Timedelta(days=1)) in gd.index else None,
                   funding_yesterday=None if y_ not in f_.index else round(float(f_[y_])*100,4),median=None if y_ not in med.index or med[y_]!=med[y_] else round(float(med[y_])*100,4),
                   unknown=bool(unk),why=unk,events_yesterday=int(funding_counts().get(y_,0)))
    return r
def rt_history(m,pr,I_,F,start='2013-01-01'):
    # 7.4: the real-money configuration on the whole history, for the missed-opportunity audit. Funding is not pinned here (the past
    # does not change, and pinning from another start would add rows to the live twin's pinned file)
    fee=(LVB.st.get('fees') or [.0025,.0025]) if LVB else [.0025,.0025]; nm,fp,key=rt_exchange(fee); trips=rt_trips(pr,I_,F,nm,key)
    fu=W7.load_funding(collected=FUNDX); allow,gd,f_,med=funding_gate(fu,I_['b5'].index)
    rf=pd.Series([0.],index=[pd.Timestamp('2010-01-01',tz='UTC')])
    r=SIMRT(allow,I_,start=start,capital=1000.,F=F,trips=trips,rf=rf,exchange=nm,funding=fu,short=0.)   # no short, like the real account
    return r,gd,fp
OPPS={'o':None,'day':None,'busy':False,'error':None}
OPPF=f'{HOME}/state/opps.json'
def opps_job():
    if OPPS['busy'] or not CUR or SIMRT is None or OPPS['day']==CUR.get('day'): return
    OPPS['busy']=True
    try:
        t0=time.time(); m,pr,I_,F=CUR['m'],CUR['pr'],CUR['I'],CUR['F']; day=CUR.get('day')
        r,gd,fp=rt_history(m,pr,I_,F,'2013-01-01'); HLT.checkpoint()          # V0.11 F3 (FB-13): research pauses between its parts while a money step runs
        o=OPP.audit(r['days'],pr['E0'],pr['d'].close,r.get('L'),gd); HLT.checkpoint()
        t1=time.time()
        try: o['swing_map']=OPP.swing_map(m); o['swing_map']['built_sec']=round(time.time()-t1,1)       # 7.5: every swing at every scale, on the minute data
        except Exception as e_: o['swing_map']={'error':f'{type(e_).__name__}: {e_}'[:200]}; log('swing map',traceback.format_exc()[-300:])
        o.update(made=dt.datetime.now(dt.timezone.utc).isoformat()[:19],built_sec=round(time.time()-t0,1),version=PKG,fees=fp,
                 config='V7 ספוט כמו בחשבון האמיתי: ליבה, קניית טווח עם מסנן מימון, בלי שורט ובלי ריבית, בעמלות החשבון, מ-1,000$ ב-2013')
        json.dump(jclean(o),open(OPPF+'.tmp','w',encoding='utf-8'),ensure_ascii=False,default=str); os.replace(OPPF+'.tmp',OPPF)
        OPPS.update(o=o,day=day,error=None); log(f'missed-opportunity audit built in {time.time()-t0:.1f}s, {len(o["zz20"]["legs"])} legs')
    except Exception as e: OPPS['error']=f'{type(e).__name__}: {e}'[:200]; log('opps',traceback.format_exc()[-500:])
    finally:
        # 9.9.9: the lab's daily inputs do not depend on the audit above (9.9.8: a failing audit silently stopped the whole live lab)
        try:
            if 'r' in locals(): lab_daily(CUR['m'],r['days'])
        except Exception: log('lab daily',traceback.format_exc()[-400:])
        OPPS['busy']=False
def lab_daily(m,rt_days):
    """7.7: once a day, in the audit's thread: market states, the lab's history and new live records, the swings' history,
    the swing-quality table, and research round 13 (on whatever data this computer has collected)."""
    if not conf.get('lab_on',True) or X7['lab'] is None: return
    X7['busy']=True
    try:
        cl=m.close.resample('1D').last().dropna()
        try: X7['states']=BR.states(cl)[0]
        except Exception: log('states',traceback.format_exc()[-200:])
        fees=None
        try:
            f_=(LVB.st.get('fees') if LVB else None)
            if f_: fees=(float(f_[0]),float(f_[1])+.0005)        # the account's maker and taker fees; taker plus half a spread
            if LVB and fee_meas_on():                             # V0.02: the maker and taker fees the balance measured (declared where not measured yet)
                fm_=LVB.fee_model(); fees=(float(fm_['rate']),float(fm_.get('taker') if fm_.get('taker') is not None else fm_['declared'][1])+.0005)
        except Exception: pass
        ext={}
        for f_,vc in (('history_v7v.csv','v7v'),('history_v7.csv','v7')):
            try:
                h_=pd.read_csv(f'{HOME}/state/{f_}'); tc='t'
                sr=pd.Series(h_[vc].values,index=pd.to_datetime(h_[tc],utc=True)).resample('1D').last().dropna(); sr.index=sr.index.normalize(); ext[f_]=sr
            except Exception: pass
        X7['lab'].daily(m,rt_days,states=X7['states'],fees=fees,ext_values=ext); HLT.checkpoint()      # V0.11 F3 (FB-13)
        X7['sw'].daily(m); HLT.checkpoint()
        try: R13.run(HOME,m,log)
        except Exception: log('round 13',traceback.format_exc()[-300:])
    except Exception as e: X7['err']=f'{type(e).__name__}: {e}'[:200]; log('lab daily',traceback.format_exc()[-500:])
    finally: X7['busy']=False
def lab_step(m):
    if X7['lab'] is None or X7.get('stepping'): return
    X7['stepping']=True
    try:
        mt=m.iloc[-6*1440:]
        try: X7['lab'].step(mt)
        except Exception: log('lab step',traceback.format_exc()[-300:])
        try: X7['sw'].step(mt)
        except Exception: log('swings step',traceback.format_exc()[-300:])
    finally: X7['stepping']=False
def sw_context():
    """What the swings snapshot records about the market besides the recording."""
    o={}
    try:
        cs=C[0].snapshot() if C[0] else {}; o['funding_binance']=(cs.get('funding_now') or {}).get('binance'); o['fng']=(cs.get('fear_greed') or {}).get('value')
        o['oi_1h_pct']=cs.get('oi_1h_pct')
    except Exception: pass
    try: o['macro']=MC.near(pd.Timestamp.now(tz='UTC'),HOME,before_h=24,after_h=24)
    except Exception: pass
    try:
        if X7['states'] is not None and len(X7['states']): o['state']=int(X7['states'].dropna().iloc[-1])
    except Exception: pass
    try:
        m_=CUR.get('m')
        if m_ is not None: d_=m_.close.iloc[-40*1440:].resample('1D').last().dropna(); o['sig30']=float(np.log(d_).diff().iloc[-31:-1].std())
    except Exception: pass
    return o
def lab_view(detail=None):
    if X7['lab'] is None: return {'error':'המעבדה לא עלתה'}
    o=X7['lab'].view(detail); o['r13']=R13.load(HOME); o['daily_busy']=X7['busy']; o['daily_error']=X7['err']; o['whynot']=whynot()
    return o
def forecasts_view():
    if X7['fc'] is None: return {'error':'לוח התחזיות לא עלה'}
    if X7['fcb'] is None or time.time()-X7['fcb_t']>120:
        X7['fcb']=X7['fc'].board(states=X7['states']); X7['fcb_t']=time.time()
    return X7['fcb']
def swings_view():
    return X7['sw'].view() if X7['sw'] is not None else {'error':'מודול התנודות לא עלה'}
def whynot():
    """7.7: why the bot is (not) buying or selling right now: every gate between the market and an order, with its state."""
    rows=[]; add=lambda g,ok,d: rows.append(dict(gate=g,state=ok,detail=d))
    st_=(LVB.status or {}) if LVB else {}; pl=(LVB.plan or {}) if LVB else {}; tw=pl.get('twin') or {}
    md=st_.get('mode','off'); add('החשבון האמיתי', 'פתוח' if md=='live' else ('נייר' if md=='shadow' else 'כבוי'), {'live':'פקודות אמיתיות נשלחות','shadow':'מצב צל: פקודות על נייר במחירי CEX.IO','off':'המסחר האמיתי כבוי; הכול כאן על נייר'}.get(md,md))
    hs=[h.get('kind') for h in (st_.get('halts') or [])]; ps=list((st_.get('pauses') or {}).keys())
    add('עצירות', 'חוסם' if (hs or ps) else 'פתוח', ('עצירות: '+', '.join(hs+ps)) if (hs or ps) else 'אין עצירות')
    try:
        E0=CUR['I']['E0'] if CUR and 'E0' in CUR.get('I',{}) else (CUR['pr']['E0'] if CUR else None)
        if E0 is not None and len(E0):
            e=E0.dropna(); last=float(e.iloc[-1]); k=1
            for v_ in e.iloc[-2::-1]:
                if float(v_)==last: k+=1
                else: break
            tgt=tw.get('core_target'); tgt=tgt if tgt is not None else ((S.get('v7') or {}).get('target'))
            if isinstance(tgt,(list,dict)): tgt=None
            tv=None if tgt is None else (round(float(tgt)) if float(tgt)>1.5 else round(float(tgt)*100))     # the paper V7 keeps percent, the twin a fraction
            add('ליבה: הצעת המוח מול היעד', 'משתנה' if tv is not None and round(last*100)!=tv else 'יציב',
                f'המוח מציע {round(last*100)}% כבר {k} ימים; היעד המאושר {tv if tv is not None else "—"}%. יעד משתנה רק אחרי 5 ימים באותה הצעה'+(f' (עוד {max(0,5-k)} ימים)' if tv is not None and round(last*100)!=tv else ''))
    except Exception as e_: add('ליבה','לא ידוע',type(e_).__name__)
    b=tw.get('bid') or {}; g=tw.get('gate') or {}; px=pl.get('px') or S.get('price')
    if b:
        dist=None if not (b.get('level') and px) else round((float(px)/float(b['level'])-1)*100,2)
        add('קניית טווח', 'חסום' if g.get('high_yesterday') else ({'placed':'ממתינה','filled':'בוצעה'}.get(b.get('state'),'פתוח') if b.get('state') else 'פתוח'),
            (f"רמה {b.get('level'):,.0f}$, המחיר {dist}% מעליה" if b.get('level') and dist is not None else 'אין רמה היום')+(f"; תנודתיות {b.get('vol_ratio')} מול נדרש {b.get('vol_needed')}" if b.get('vol_needed') else '')
            +('; מסנן המימון חוסם היום (מימון אתמול מעל החציון)' if g.get('high_yesterday') else ''))
    sw=pl.get('swing') or {}
    if sw and RSF('missed').get('whynot_swing',True):            # 9.9.3 (N9): the swing's real gating, not only its signal
        g_=swing_gates(); sig_=f"סיכוי {round((sw.get('p') or 0)*100)}% מול סף {round((sw.get('theta') or 0)*100)}%"; open_=(sw.get('p') or 0)>=(sw.get('theta') or 1)
        if not g_.get('swing_on',True): add('תנודה קצרה','כבוי',sig_+'; השרוול כבוי בהגדרות')
        elif md=='live' and not g_.get('swing_real'): add('תנודה קצרה','נייר בלבד',sig_+'; בכסף אמיתי רק עם safety.swing_real והמשפט שלה (כבוי): כל אות נרשם בנייר')
        elif md=='live' and g_.get('swing_needs_confirm',True) and not g_.get('swing_ok'): add('תנודה קצרה','ממתין למשפט',sig_+'; בכסף אמיתי רק אחרי המשפט שלה')
        else: add('תנודה קצרה','פתוח' if open_ else 'סגור',sig_)
    elif sw: add('תנודה קצרה', 'פתוח' if (sw.get('p') or 0)>=(sw.get('theta') or 1) else 'סגור', f"סיכוי {round((sw.get('p') or 0)*100)}% מול סף {round((sw.get('theta') or 0)*100)}%")
    sh=pl.get('short') or {}
    if sh: add('שורט', 'חלון פתוח' if sh.get('window') else 'סגור', 'בספוט אין שורט; מוצג על נייר בלבד' if sh.get('window') else 'יעד הליבה מעל 25%')
    try:
        lim=st_.get('limits') or {}; mq=float(lim.get('quoteMin') or 10)
        eq=st_.get('equity')
        if eq: add('מינימום פקודה', 'מידע', f'שינוי של פחות מ-{mq:.0f}$ ({mq/eq*100:.1f}% מהחשבון) לא נשלח')
    except Exception: pass
    try:
        nr=MC.near(pd.Timestamp.now(tz='UTC'),HOME,before_h=24,after_h=6)
        add('אירוע מאקרו', 'קרוב' if nr else 'אין', (f"{nr['name']} {'בעוד' if nr['hours']>=0 else 'לפני'} {abs(nr['hours'])} שעות; V7 לא משנה התנהגות סביב אירועים (מעבדה בודקת כללים כאלה)") if nr else 'אין אירוע ב-24 השעות הקרובות')
    except Exception: pass
    if X7['lab'] is not None:
        ap=X7['lab'].approved(); el=[r for r in X7['lab'].reg['rules'] if r['status']=='eligible']
        add('מעבדה', 'יש מאושרים' if ap else ('ממתין לאישור' if el else 'אין'), (f'{len(ap)} כללים מאושרים' if ap else 'אף כלל לא אושר: החשבון סוחר רק לפי V7')+(f'; {len(el)} עברו את המבחן וממתינים לאישורך' if el else ''))
    if X7['sw'] is not None:
        for c_ in (X7['sw'].view().get('current') or []):
            if c_['size'] in (2.,5.) and c_.get('dir'):
                q=c_.get('swq') or {}
                add(f"תנודה של {c_['size']:g}%", 'עלייה' if c_['dir']==1 else 'ירידה', f"מ-{c_.get('start_px')} ({c_.get('start')}); עד עכשיו {c_.get('so_far_pct')}%; היפוך מתחת/מעל {c_.get('turn_at')}"+(f"; סיכוי להגיע ל-2.5× {round(q['p']*100)}% (בסיס {round(q['base']*100)}%)" if q.get('p') else ''))
    return dict(t=time.strftime('%Y-%m-%d %H:%M',time.gmtime()),rows=rows)
def opps_view():
    o=OPPS.get('o')
    if o is None and os.path.exists(OPPF):
        try: o=json.load(open(OPPF,encoding='utf-8'))
        except Exception: o=None
    if o is None: return {'status':'מחשב את הבדיקה על כל ההיסטוריה (כדקה, כמה דקות אחרי ההפעלה).' if not OPPS.get('error') else 'נכשל: '+OPPS['error']}
    return dict(o,busy=OPPS['busy'],research=TL.ROUND9,research10=TL.ROUND10,research11=TL.ROUND11+TL.ROUND12+TL.ROUND13)
def flush_rec():
    try:
        if REC[0] is not None: REC[0].flush(close_open=True)
    except Exception: pass
def verify_job(quick=False):
    if VER['busy']: return
    VER['busy']=True
    try:
        r=VF.run(HOME,live=LVB,quick=quick,log=log); r['version']=PKG
        wjson(f'{HOME}/state/verify.json',r); VER['res']=r
        if r['summary']['fail']: A.ev('verify',f"בדיקת ההתקנה: {r['summary']['fail']} בדיקות נכשלו. פרטים בדף 'נתונים'",True,3600)
    except Exception: log('verify',traceback.format_exc()[-400:])
    finally: VER['busy']=False
def _files(d,pat=None):
    if AIO.safe_on():          # V0.11 stage 1 (FB-4): a file renamed or deleted while it is listed is skipped, not the rest of the folder
        return [dict(name=f,kb=round(sz/1024,1),age_h=round((time.time()-mt)/3600,1)) for f,sz,mt in AIO.list_files(d,pat)]
    out=[]
    try:
        for f in sorted(os.listdir(d)):
            fp=os.path.join(d,f)
            if os.path.isfile(fp) and (pat is None or pat in f): out.append(dict(name=f,kb=round(os.path.getsize(fp)/1024,1),age_h=round((time.time()-os.path.getmtime(fp))/3600,1)))
    except Exception: pass
    return out
def data_view():
    """7.6: everything about data on one page: the recorder's streams, every collector source, the verification, the macro calendar."""
    o=dict(version=PKG)
    try: o['record']=REC[0].view() if REC[0] is not None else {'on':False,'error':'ההקלטה לא עלתה'}
    except Exception as e: o['record']={'error':type(e).__name__}
    try:
        cs=C[0].snapshot() if C[0] is not None else {}; o['sources']=cs.get('sources') or []
        o['live']={k:cs.get(k) for k in ('fear_greed','onchain_now','coinmetrics','cex_quotes','macro_dates','etf','dvol_now','oi_1h_pct')}
    except Exception as e: o['sources']=[]; o['live']={'error':type(e).__name__}
    o['verify']=VER.get('res') or VF.load(HOME); o['verify_busy']=VER['busy']
    try: o['macro']=dict(upcoming=MC.upcoming(HOME,days=45),last_known=MC.last_known(HOME),near=MC.near(pd.Timestamp.now(tz='UTC'),HOME,before_h=24,after_h=24))
    except Exception as e: o['macro']={'error':type(e).__name__}
    o['files']=dict(collect=_files(f'{HOME}/data/collect'))
    try: o['clock_rows']=C[0].fwd.clock_view() if C[0] is not None and EN('collect')!='off' else []; o['alarms']=[t_ for _,_,t_ in C[0].fwd.alarms(started=STARTED)] if C[0] is not None and EN('collect')!='off' else []      # V0.11 S2D (X5): the data clock
    except Exception as e: o['clock_rows']=[]; o['alarms']=[type(e).__name__]
    try: o['dq_monitor']=dict(mode=EN('dq'),**DQX.view())
    except Exception as e: o['dq_monitor']=dict(error=type(e).__name__)
    # 9.9.3 (stage 1): on-chain source and its consistency check, the clock, the gap fill at start, the last bar's data-quality record
    o['onchain']=dict(info=OCK.get('info'),check=OCK.get('res') or (json.load(open(OCKF,encoding='utf-8')) if os.path.exists(OCKF) else None),busy=OCK['busy'])
    o['clock']=dict(offset_s=clock_offset(),samples=CLK.get('n'),limit_s=DQF('clock_pause_s',30)); o['fill']=S.get('data_fill'); o['dq']=CYC.get('dq')
    o['what']=[dict(name='Bitstamp',kind='שניות + ספר 10 ש\'',why='המחיר שהבוט מחליט עליו; תנועות בתוך הדקה'),dict(name='Binance',kind='שניות + ספר 20 רמות',why='הבורסה הגדולה: מי מוביל את מי'),
               dict(name='CEX.IO',kind='עסקאות כל 30 ש\', ספר כל 15 ש\'',why='הבורסה שהכסף נמצא בה: מרווח וסטייה'),dict(name='חיסולים',kind='כל אירוע',why='גלי חיסולים בתחתיות ובשיאים')]
    return o
LVB=None; TOKEN=_secrets.token_hex(16); RTX={'short':None,'short_t':0}
EXCH_CFG=conf.get('exchange','binance') if conf.get('exchange','binance') in W6.EXCHANGES else 'binance'; MONTHLY=float(conf.get('monthly_deposit') or 0)
# 8.0: the paper accounts pay the fee the real account pays (fills, else the exchange's declared fee, else 0.25%), whatever "exchange" says.
# 7.9 on the user's PC still had "exchange": "binance", so its paper accounts paid 0.1% a side while the account pays 0.25%.
# "paper_fee": "exchange" in config.json brings back the old behaviour (the fee table of the named exchange).
def fee_verified_now():
    """V0.02: for the error engine: is the maker fee measured from the balance, and what is it"""
    try:
        if not LVB or not fee_meas_on(): return None
        fm_=LVB.fee_model(); return dict(maker_measured=fm_.get('observed') is not None,maker=fm_.get('rate'))
    except Exception: return None
def fee_meas_on():
    """V0.02: live.safety.fee_measured (on unless config.json turns it off)"""
    return bool(((conf.get('live') or {}).get('safety') or {}).get('fee_measured',True))
def fee_min_n():
    try: return int(((conf.get('live') or {}).get('safety') or {}).get('fee_min_fills',2) or 2)
    except Exception: return 2
def paper_fee_profile():
    try: st_=json.load(open(f'{HOME}/state/live/state.json',encoding='utf-8'))
    except Exception: st_={}
    fm_=LV.fee_model_from(st_,measured=fee_meas_on(),min_n=fee_min_n()); r_=float(fm_['rate'])
    tk_=float(fm_.get('taker') if fm_.get('taker') is not None else fm_['declared'][1])          # V0.02: the taker fee apart (measured or declared)
    return dict(fm=r_,ft=max(r_,tk_),slip=.0005),fm_
PAPER_FEE_MODE=str(conf.get('paper_fee','account')).lower()
if PAPER_FEE_MODE=='account':
    PFP,PFM=paper_fee_profile(); W6.EXCHANGES['account']=PFP; W7.EXCHANGES['account']=PFP; EXCH='account'
else: PFP,PFM=W6.EXCHANGES[EXCH_CFG],None; EXCH=EXCH_CFG
RFX=f'{HOME}/data/collect/fred_DTB3.csv'
PARAM=dict(mode='D',capital=1000.,fee=.001,slip=.0005,th=.2,cap=.1,capd=.1,gate=.8)
ACM=ACX.Accounts(HOME); ACCTS={}; MARG={}
def halt_v006(b_):
    """V0.06 (engine_safety.halt_entry_v006, the research's recommendation): once, an account with no mode of its own chosen on the page
    and no BOT_HALT_MODE moves from 'warn' to 'entry': what the bot finds by itself (books and exchange disagree, an order it did not
    send, another copy) blocks new buys; exits go on. The page sets any mode back; that choice is kept."""
    if not ES('halt_entry_v006') or b_.st.get('halt_v006') or os.environ.get('BOT_HALT_MODE'): return False
    b_.st['halt_v006']=True
    if b_.st.get('halt_mode') or (b_.cfg.get('auto_halt') not in (None,'warn')): b_.save(); return False
    b_.st['halt_mode']='entry'; b_.save(); log('halt mode',b_.name,'warn -> entry (V0.06)'); return True
SUP=HLT.Supervisor(log=lambda *a: log(*a)); LOOP=LP.Loop(HOME,log=lambda *a: log(*a),notify=lambda t: tg(t),cfg=RSF('loop')); BRN=BSH.Brain(HOME,log=lambda *a: log(*a)); ANA=AN.Analyst(HOME,log=lambda *a: log(*a)); BHX={'h':None}; AIB=AB.AIBrain(HOME,log=lambda *a: log(*a)); P9=PM.Engine(HOME,log=lambda *a: log(*a))
TRL=TRLM.Trials(HOME)      # V0.06: the one register of trials, and the forward vault
try:
    TRL.backfill(); TRL.make_vault(TRLM.FORWARD['name'],TRLM.FORWARD['start'],TRLM.FORWARD['spec'],TRLM.FORWARD['every'],TRLM.FORWARD['first_eval'])
    for f_,m_ in LP.FAM.items():
        if f_ in getattr(LP,'FAM_OPT',()): continue         # V0.11 H61 fix round: counted when first recorded (hv_gate_vals), not with every switch off
        TRL.add('family','loop',f_,'loop',key=f'family|{f_}',note=str(m_.get('test') or '')[:200])
    for s_ in ('mag_1d','mag_7d'): TRL.add('test','magnitude',s_,'magnitude',key=f'test|magnitude|{s_}')
except Exception as e_: log('trials',repr(e_)[:200])
AISUP=AIS.Supervisor(HOME,key_path=AIB.key_path,log=lambda *a: log(*a),cfg=conf.get('aisuper'),trials=TRL,notify=lambda t: tg(t))      # V0.06: the supervisor (Claude through the API; reads only)
AISUP.tool_fn=lambda n_,i_: aisuper_tool(n_,i_)      # V0.07: its read-only tools
AISUP.cut=AIB.cut=UNI.cut=PRV.cut                    # V0.11 second fix round FIND (S2D-D7): the text of a tool or of a view that failed (it can name a file by its full path) is cleaned, then cut
if 'rules_l4' not in (RSF('loop') or {}): LOOP.cfg['rules_l4']=str(cfgv('loop','rules','L4')).upper()=='L4'      # V0.06: the loop's rules L4 (anytime-valid, fixed evaluation dates, a ramp)
LOOP.real_bench='v7' if cfgv('profit','real_earns_interest',False) else ('v7ns' if str(cfgv('profit','bench','v7ns'))=='v7n' and ES('spot_bench_v006') else str(cfgv('profit','bench','v7ns')))      # V0.06: v7n kept V7's short, which a spot account cannot hold      # V0.05: the real account against V7 without the interest it cannot earn
import authority as AUT
AUTH=AUT.Authority(LOOP,notify=lambda t: tg(t),log=lambda *a: log(*a),limits=dict(expand_auto=not ES('authority_reduce_only',True)))      # V0.02: the authority the user turns on (authority.py)
AUTH.mode_fn=EN; AUTH.note_fn=lambda *a: auto_note(*a)          # V0.11 stage 2 (S2E fix round): from the first bar after a start (AUTH.champion_target), not only from the first auth_sync
def auth_sync():
    """V0.11 (S0-21, engine_safety.authority_reduce_only, default on): the authority acts by itself only to lower risk; what raises it (the AI's
    authority, the champion the core follows, the experiment, an expanding lesson) is a proposal the user approves through the governance
    delay. Read at every call, so the safety page's switch applies at once. Off = V0.10 (expand_auto: it raises by itself)."""
    AUTH.lim['expand_auto']=not bool(ES('authority_reduce_only',True)); AUTH.mode_fn=EN      # V0.11 stage 2 (S2E fix round): the owner's two switches
def auto_note(code_,text_,kind_):
    """V0.11 stage 2 (S2E fix round, O24(a)): one line in the main account's gap ledger for an act on real money that was made, or that waits, by enforce.raise_by_owner / demote_by_owner"""
    b_=ACCTS.get('main') or LVB
    if b_ is not None and hasattr(b_,'_block'): b_._block(code_,text_,sleeve='harvest' if str(kind_).startswith(('hv_','release')) else 'core',side='*',key=(code_,str(kind_)))
def _auth_asks():
    """may a proposal of the authority be on the card and approved: engine_safety.authority_reduce_only, or one of the owner's two switches on 'on' (V0.11 stage 2, S2E fix round)"""
    return bool(ES('authority_reduce_only',True)) or 'on' in (EN('raise_by_owner'),EN('demote_by_owner'))
def lead_level(route_,own_):
    """V0.11 stage 2 (S2E second fix round, S2E-R1): when the end of a lead over the main core becomes due: (the last target of it that was applied, whether it led the core at all). Its own record
    (own_); what the plan sent when the envelope stood between (enforce.envelope on, or the owner demoted the route); with no record at all, the target the core keeps in its books. The AI
    leads while it has a decision in force; the champion only when the AI does not"""
    A_=AIB.st.get('authority') or {}; C_=AUTH.A.get('champion') or {}; E_=A_.get('end'); b_=ACCTS.get('main') or LVB
    ai_=bool(A_.get('on')) and ((E_.get('led') is not False) if isinstance(E_,dict) else AIB.says() is not None)
    ch_=bool(AUTH.A.get('on')) and bool(C_) and not AUTH.A.get('frozen') and int(C_.get('off') or 0)<AUT.OFF_DAYS
    led_=(ai_ or not ch_) if route_=='ai' else not ai_
    S_=(env_state().get('main') or {}) if EN('envelope')!='off' else {}; T_=(S_.get('real') or {}).get('T')
    if S_.get('mode')=='on' and T_ is not None: own_=float(T_)
    if own_ is None and b_ is not None and ((b_.st or {}).get('core') or {}).get('by') is None: own_=hold_kept(b_.st)
    return own_,led_
AUTH.level_fn=lambda route_,own_: lead_level(route_,own_)
def lead_after(route_,v7_):
    """V0.11 last checks (S2E-E3): THE answer to who leads the main core once the end of a lead (route_: 'ai' or 'champion') is in force: dict(key, he, now=its target in the first step, full=where its ramp
    ends, ramp). The row, the click and the moment the yes comes into force all ask here. In the core's own order (the AI, the champion, the one decision, V7), by the same functions that give the
    core its target, run on copies: nothing changes. now / full None: not known, which counts as a raise"""
    import copy
    v7_=None if v7_ is None else float(v7_); A_=AIB.st.get('authority') or {}
    if route_!='ai' and A_.get('on') and not ((A_.get('end') or {}).get('led') is False) and (A_.get('end') or AIB.says() is not None):
        r_=None
        if v7_ is not None:
            X_=copy.copy(AIB); X_.st=dict(AIB.st,authority=copy.deepcopy(A_),rt_hist=[list(x_) for x_ in AIB.st.get('rt_hist') or []]); r_=X_.real_target(base=v7_)
        return dict(key='ai',he='מוח ה-AI',now=(r_ or {}).get('target'),full=(r_ or {}).get('raw'),ramp='עוד עלייה מוגבלת בכל 24 שעות')
    C_=AUTH.A.get('champion') or {}
    if route_=='ai' and AUTH.A.get('on') and C_:
        try: r_=None if v7_ is None else AUTH.peek(v7_,loop_exposure)
        except Exception as e_: r_=None; log('next lead',repr(e_)[:160])
        leads_=not AUTH.A.get('frozen') and int(C_.get('off') or 0)<AUT.OFF_DAYS
        if r_ or leads_ or v7_ is None: return dict(key='champion:'+str(C_.get('f')),he=f"האלוף של הלולאה ({C_.get('f')})",now=(r_ or {}).get('target'),full=(r_ or {}).get('raw'),ramp='עד 25 נקודות ביום',note=' המעטפת יכולה לעצור חלק מהעלייה הזו.' if EN('envelope')=='on' else '')
    try: one_=ES('consensus') and {**CNS.ROUTE,**(conf.get('one') or {}),**((one_paper().st or {}).get('route') or {})}.get('mode')=='real' and CNS.approved((one_paper().st or {}).get('route')) is not None
    except Exception: one_=False
    if one_: return dict(key='one',he='ההחלטה האחת (צעד מאושר סביב היעד של V7)',now=None,full=None,ramp='')
    return dict(key='v7',he='V7',now=v7_,full=v7_,ramp='')
AUTH.next_fn=lambda v7_: lead_after('champion',v7_)
def leads_held():
    """the leads over the real core that ended and are held until the owner answers, in words and numbers: the weekly report repeats them (the core can stay under V7 for as long as nobody answers)"""
    out_=[]; A_=AIB.st.get('authority') or {}; E_=A_.get('end')
    if A_.get('on') and isinstance(E_,dict): out_.append('מוח AI: '+ai_off_text())
    x_=AUTH.held()
    if x_: out_.append(x_['he']+': '+x_['text'])
    return out_
def ai_off_text():
    """the row of the end of the AI's authority, with the numbers of now"""
    E_=(AIB.st.get('authority') or {}).get('end') or {}; nx_=lead_after('ai',E_.get('v7')); d_=AUT.lead_dir(E_,E_.get('v7'),nx_); h_=f"פסק הדין של הלולאה על מוח ה-AI הוא עכשיו {E_.get('verdict')}"
    if E_.get('led') is False: return h_+'. הוא לא הוביל את הליבה כשהגיע הסיום (האלוף של הלולאה מוביל), ולא יוביל אותה. לסיים את הסמכות שלו? בתוקף 24 שעות אחרי האישור.'
    return h_+', ולכן '+AUT.lead_he(E_,E_.get('v7'))+(' לסיים את הסמכות שלו ולחזור ליעד של V7? ' if nx_['key']=='v7' else ' לסיים את הסמכות שלו? ')+AUT.lead_ask(d_,E_,E_.get('v7'),nx_)
def ai_off_dir(v7_):
    """which way the end of the AI's authority moves the core now: 'lower' only when its target in force is above the one of who leads after it (V7's own, or the champion's: lead_after); below it, equal or
    not known: 'raise'"""
    E_=(AIB.st.get('authority') or {}).get('end'); h_=AIB.st.get('rt_hist') or []
    try: return AUT.lead_dir(E_ if isinstance(E_,dict) else dict(level=float(h_[-1][1]) if h_ else None),v7_,lead_after('ai',v7_))          # S2E second fix round: 'end': it ended, and is held
    except Exception as e_: log('ai end','direction',repr(e_)[:160]); return 'raise'
def ai_authority_end(v7_):
    """9.9.2: the AI's authority over the real core ends when the loop's verdict is no longer 'candidate'. V0.11 stage 2 (S2E fix round, O24(a)): the core then goes back to V7's own target, so it is
    an act with a direction like the others: 'off' = at once; 'shadow' = at once, and recorded; 'on' = one row on the list of proposals until the owner answers. True when it ended now.
    S2E second fix round (S2E-R1): while it waits (also after his no, and during the 24 hours after his yes) the AI decides nothing any more: authority['end'] is the record of authority.lead_end,
    which AIB.real_target reads. One that is held already goes on waiting while raise_by_owner is on, also in a moment when V7 is under its level"""
    vd_=((LOOP.st.get('verdicts') or {}).get('ai') or {}).get('verdict'); A_=AIB.st.get('authority') or {}; E_=A_.get('end') if A_.get('on') and isinstance(A_.get('end'),dict) else None
    if not A_.get('on') or vd_=='מועמד לקידום' or (vd_ is None and E_ is None):
        if E_ is not None:
            with AIB.lock: A_.pop('end',None); AIB.save()          # a candidate again: it leads again, from what the core holds (its clamp's record)
        if LOOP.st.pop('ai_off',None) is not None: gov_cancel('ai_off','הסיבה להצעה כבר לא מתקיימת')
        return False
    if vd_ is None: vd_=E_.get('verdict')          # the loop has no verdict now (a start, a file that was lost): the end that was due stays due
    if E_ is not None: E_.update(v7=None if v7_ is None else round(float(v7_),4),verdict=str(vd_))
    d_=ai_off_dir(v7_); m_='on' if E_ is not None and EN('raise_by_owner')=='on' else EN('demote_by_owner' if d_=='lower' else 'raise_by_owner')
    if m_=='on':
        if E_ is None:
            h_=AIB.st.get('rt_hist') or []; ms_=dict(AB.AUTH_SAFE,**((AIB.st.get('cfg') or {}).get('auth_safety') or {})).get('max_step'); l_,led_=lead_level('ai',float(h_[-1][1]) if h_ and ms_ else None)
            with AIB.lock:
                E_=A_['end']=dict(level=None if l_ is None else round(float(l_),4),since=time.strftime('%Y-%m-%d',time.gmtime()),verdict=str(vd_),v7=None if v7_ is None else round(float(v7_),4),**({} if led_ else dict(led=False))); AIB.save()
            d_=ai_off_dir(v7_); new_h=True
        else: new_h=False
        o_=LOOP.st.get('ai_off') or {}; new_=o_.get('state') not in ('waiting','rejected') or (o_.get('state')=='rejected' and time.time()-float(o_.get('answered') or 0)>28*86400)
        if new_ or (o_.get('state')=='waiting' and o_.get('dir')!=d_):
            LOOP.st['ai_off']=dict(state='waiting',dir=d_,since=o_.get('since') if not new_ else time.strftime('%Y-%m-%d',time.gmtime()),verdict=str(vd_)); LOOP.save()
        if new_ or new_h: tg('מוח AI: '+ai_off_text()+' התשובה בדף הכללים, הצעות. הדוח השבועי יחזור על זה כל עוד זה מחכה.')          # once when it starts (and when it is asked again after 28 days)
        auto_note('demote_wait' if d_=='lower' else 'raise_wait','סיום הסמכות של מוח ה-AI על יעד הליבה מחכה לתשובה שלך','ai_off'); return False
    r_=AIB.check_authority(vd_)
    if r_:
        LOOP.st.pop('ai_off',None)
        if m_=='shadow': auto_note('demote_auto' if d_=='lower' else 'raise_auto','הסמכות של מוח ה-AI על יעד הליבה נגמרה לבד: פסק הדין השתנה','ai_off')
    return r_
def ai_off_apply(args=None):
    """the owner's yes to the end of the AI's authority (a lowering one: at once; else 24 hours after it): checked again now. args: next=who was to lead the core after it when he approved (S2E-E3)"""
    E_=(AIB.st.get('authority') or {}).get('end') or {}; nx_=(args or {}).get('next')
    if nx_ and ai_off_dir(E_.get('v7'))=='raise' and lead_after('ai',E_.get('v7'))['key']!=nx_: return dict(ok=False,code='next',error=AUT.NEXT_ERR)
    vd_=((LOOP.st.get('verdicts') or {}).get('ai') or {}).get('verdict') or E_.get('verdict')          # (no verdict now: the one its end came due by)
    if not AIB.check_authority(vd_): return dict(ok=False,error='הסיבה להצעה כבר לא מתקיימת')
    LOOP.st.pop('ai_off',None); LOOP.save(); return dict(ok=True)
TL.BACKUP_CFG.update({k_:v_ for k_,v_ in (conf.get('backup') or {}).items() if k_ in TL.BACKUP_CFG})      # V0.02: the full backup (config.json "backup")
REG.SAFE.update({k_:bool(v_) for k_,v_ in RSF('registry').items() if k_ in REG.SAFE})          # 9.9.3 batch C4: recheck and caveats
for M_,sec_ in ((HNS,'harness'),(FAC,'factory'),(LRN,'learning'),(MS,'missed'),(RGM,'forecasts'),(HZM,'forecasts'),(PLG,'forecasts')): M_.SAFE.update({k_:bool(v_) for k_,v_ in RSF(sec_).items() if k_ in M_.SAFE})
try: CLM.SAFE.update(lanes=bool(cfgv('data','collect_lanes',True)),seen_s=float(cfgv('data','collect_seen_s',600) or 600))      # V0.11 stage 1 (FB-10): the collector's two lanes
except Exception: pass
OPS.SAFE['uptime_v2']=bool(ES('uptime_v2',True))      # V0.11 stage 1 (FB-10): uptime by distinct minutes, with the cause of every long gap
LOOP.test_check=lambda tid: REG.recheck(tid,S.get('price'))                                     # a family's 'passed' recomputed (R3 at the price now)
def _route_check(route):
    """9.9.3 (K3): before a promotion to real money is accepted, the route's own test computed again on today's data."""
    if route!='harvest': return dict(ok=False,why='מסלול לא מוכר')
    r_=REG.recheck('R3',S.get('price')) or {}; return dict(ok=r_.get('passed') is True,why=r_.get('why'))
LOOP.route_check=_route_check
AIL=AB.AIBrain(HOME,log=lambda *a: log(*a),state='ailocal.json'); AIL.st['cfg'].update(on=True,mode='local',every_h=4); AIB.st.setdefault('book',[])
RA=RSK.Authority(HOME,cfg=conf.get('risk'),log=lambda *a: log(*a),notify=lambda t: tg(t)); ALLOC=ALCR.Allocator(HOME,cfg=conf.get('allocator'),log=lambda *a: log(*a))     # 9.9.3 batch C5
SMC=SMX.Machine(HOME,cfg=conf.get('state'),log=lambda *a: log(*a)); SPM=SPX.Monitor(HOME,cfg=conf.get('surprise'),notify=lambda t: tg(t),log=lambda *a: log(*a)); C5={'corr_day':None}
import news as NWS
NEWS=NWS.News(HOME,cfg=conf.get('news'),log=lambda *a: log(*a),notify=lambda t: tg(t))      # V0.03: the automatic news source (context only)
MAGN=MGT.Magnitude(HOME,log=lambda *a: log('magnitude',*a))      # V0.06: MGT (V0.05 named it MGN and so hid margin's MGN: no margin account could start)      # V0.05: the size of the next move (not its direction)
def news_loop():
    while True:
        try: n_=NEWS.poll(); (log('news',len(n_),'new') if n_ else None)
        except Exception: log('news',traceback.format_exc()[-300:])
        time.sleep(max(600.,float((conf.get('news') or {}).get('every_s',3600))))
UEV=EVT.UserEvents(HOME); FMC={'t':0,'view':None,'key':None}; EVC={'day':None,'clock':None}; P9.oc_fn=lambda: onchain_live()
GCX={}
def _by_mtime(key_,p_,fn_):
    """one derived number of a file, computed again only when the file changed"""
    try:
        s_=os.stat(p_); k_=(s_.st_mtime_ns,s_.st_size)
        if (GCX.get(key_) or (None,))[0]!=k_: GCX[key_]=(k_,fn_(p_))
        return GCX[key_][1]
    except Exception: return None
def glide_hash(v_):
    """V0.11 stage 2, S2F fix round (T4): the deposit plan as the manifest and the approval records hold it: a hash with this install's own salt (state/privacy_salt.txt, which
    no export carries), so nobody can try amounts against it. Never the amount"""
    return 'gp_'+hashlib.sha256(f'{PRV.salt()}|glide|{float(v_):.2f}'.encode()).hexdigest()[:32]
def glide_approved():
    """the hash of the last deposit plan the owner stored on the page (its approval record), or None"""
    return _by_mtime('glide_ok',f'{HOME}/state/approvals.jsonl',lambda p_: next((str((r_.get('limits') or {}).get('plan')) for r_ in reversed(ALG.approvals(HOME,10**9)) if isinstance(r_,dict) and r_.get('kind')=='glide_plan'),None))
def glide_plan_state():
    """V0.11 stage 2 (S2F, D1.4): the owner's monthly deposit plan in dollars: what the risk page kept (state/glide.json, private), else config.json's monthly_deposit
    (0 there = not set). dict(v: the plan that rules, or None; why: no_plan, plan_unreadable (a file that cannot be read is never replaced by the other source: it could be
    higher) or plan_unapproved; found: the amount that was found; hash; file: the page's file is there).
    S2F fix round (D1.4 'a change goes through the manifest and approvals'): only the plan the owner stored on the page counts. One that was written by hand, into
    state/glide.json or config.json, is a plan that is not known: the glide stays at its last value until it is stored on the page"""
    p_=f'{HOME}/state/glide.json'; o_=dict(v=None,why='no_plan',found=None,hash=None,file=os.path.exists(p_))
    try:
        x_=json.load(open(p_,encoding='utf-8'))['monthly_deposit'] if o_['file'] else conf.get('monthly_deposit') or 0
        if isinstance(x_,bool): raise ValueError('bool')
        v_=float(x_)
        if not 0<=v_<=1e6: raise ValueError('range')
    except Exception as e_: print('glide plan:',type(e_).__name__); return dict(o_,why='plan_unreadable',hash='unreadable')
    if not o_['file'] and v_==0: return o_
    h_=glide_hash(v_); ok_=h_==glide_approved(); return dict(o_,v=v_ if ok_ else None,why=None if ok_ else 'plan_unapproved',found=v_,hash=h_)
def glide_plan():
    """the deposit plan that rules (glide_plan_state), or None"""
    return glide_plan_state()['v']
def _glide_cfg(c_):
    """the plan as the main account's executor gets it: the amount, and why there is none"""
    s_=glide_plan_state(); c_['glide_monthly']=s_['v']
    if s_['why']: c_['glide_plan_why']=s_['why']
    else: c_.pop('glide_plan_why',None)
    return c_
def eng_part(plan=None,running=False):
    """the engine's part of the manifest: policy.subset_engine and, S2F fix round, the hash of the deposit plan, once there is a stored plan or the glide is not off.
    running: the plan that is there now. Else what a click of the owner approves: the plan he stored last (or `plan`, the hash he stores now), so that a click on
    another setting never approves a plan that was written by hand"""
    d_=POL.subset_engine(conf); s_=glide_plan_state()
    if s_['file'] or EN('glide')!='off':
        h_=s_['hash'] if running else plan or glide_approved()
        if h_: d_['glide_plan']=h_
    return d_
def acct_cfg(name):
    """An account's executor settings: config.json's "live" section, then the account's own settings from the page."""
    c=json.loads(json.dumps(conf.get('live') or {}))
    for k_,v_ in ACM.settings(name).items():
        if isinstance(v_,dict) and isinstance(c.get(k_),dict): c[k_].update(v_)
        else: c[k_]=v_
    c['enforce']=dict(conf.get('enforce') or {})          # V0.11 stage 1 (MB1A): the executor reads the enforce section too
    c['move_policy']=dict(conf.get('move_policy') or {})  # V0.11 stage 1 (P58): and the minimum-move policy
    if name=='main': _glide_cfg(c)      # V0.11 stage 2 (S2F, D1.4): the owner's deposit plan (None: not set, not readable or not approved); the deposits go to the main account
    return c
def notify_for(label,main):
    if main: return live_notify
    def n_(t): live_notify(f'[{label}] {t}')
    n_.critical=lambda k_,t: _live_critical(k_,f'[{label}] {t}')       # V0.11 F4 (FB-15): the account's critical pushes to the outbox too
    n_.digest=lambda key_,t: live_notify.digest(key_,f'[{label}] {t}')      # V0.11 S2D (X3)
    n_.breach=lambda cause_,t: _breach(label,cause_,t)
    return n_
try: LVB=LV.LiveBot(HOME,cfg=acct_cfg('main'),notify=live_notify,log=log)
except Exception as e_: LVB=None; print('live executor failed to start:',e_)
def risk_ask(b_):
    """V0.11 S2B third fix round (live.safety.cap_unknown_waits): one spot account's decision, asked for from inside its own step while the amount of the
    owner's cap is not known there (right after the click to real money, a balance that was missing at the bar). The Risk Authority reads every
    account as at a bar; only the caller's plan changes, so no other bot's lock is taken."""
    if not RA.C('on'): return None
    rows=[RSK.read_spot(x_,S.get('price')) for x_ in list(ACCTS.values())]+[RSK.read_margin(x_,S.get('price')) for x_ in list(MARG.values())]
    return RA.decide(rows,CYC.get('dq') or S.get('dq'),CYC.get('id'),on_demand=True)['accounts'].get(b_.name)
def cap_hooks(b_):
    b_.risk_fn=risk_ask; b_.cap_cfg=lambda: dict(on=bool(RA.C('on')),pct=RA.C('max_btc_exposure_pct'),usd=RA.C('max_btc_usd'))          # what the settings say of the owner's cap
if LVB is not None: ACCTS['main']=LVB; LVB.depth_fn=lambda side: book_depth(side); cap_hooks(LVB)          # 9.9: the depth split reads the recorder's book (only when exec_split is on)
SCN=None
def build_accounts(start=False):
    """7.8: one executor per spot account and one margin bot per margin account (main is LVB, as before)."""
    for b_ in ACCTS.values(): b_.scen=SCN                                         # 9.9.6: the shadow planner (None until it starts)
    for b_ in ACCTS.values(): b_.test_check=lambda tid: REG.recheck(tid,S.get('price'))
    for a in ACM.list():
        try:
            if a['kind']=='spot' and a['name'] not in ACCTS:
                ACCTS[a['name']]=LV.LiveBot(HOME,cfg=acct_cfg(a['name']),notify=notify_for(a['label'],False),log=log,name=a['name'],label=a['label']); ACCTS[a['name']].depth_fn=lambda side: book_depth(side); ACCTS[a['name']].scen=SCN; cap_hooks(ACCTS[a['name']])
                try: halt_v006(ACCTS[a['name']])
                except Exception: log('halt v006',traceback.format_exc()[-200:])
                if start: threading.Thread(target=ACCTS[a['name']].run,name='live_'+a['name'],daemon=True).start()
            if a['kind']=='margin' and a['name'] not in MARG:
                MARG[a['name']]=MGN.MarginBot(HOME,name=a['name'],cfg=ACM.settings(a['name']),notify=tg,log=log,label=a['label'])
                if start: threading.Thread(target=MARG[a['name']].run,name='margin_'+a['name'],daemon=True).start()
        except Exception as e_: log('account',a.get('name'),'failed to start:',type(e_).__name__,e_)
    for n_,b_ in ACCTS.items():
        # V0.11 stage 2 (S2E second fix round): laboratory rules that the audit journal took away at the start (a settings file older than his click): written, or the next start would trade them again
        try:
            x_=getattr(b_,'cfg_back',None)
            if x_ and ACM.save_settings(n_,x_).get('ok'): b_.cfg_back=None
        except Exception: log('account settings',traceback.format_exc()[-200:])
build_accounts()
# 9.9.6: the scenario engine: the shadow planner of every real account (its plan beside the existing rule, no order changes) and the live
# paper run of the existing rules (V1) and the planner (V4) side by side (config 'scen': enabled, shadow, paper, model, paths, risk)
if cfgv('scen','enabled',True):
    try: SCN=SCNL.Live(HOME,conf.get('scen') or {},log=log)
    except Exception as e_: SCN=None; print('scenario engine failed to start:',e_)
for b_ in ACCTS.values(): b_.scen=SCN
def _hook_tests():
    for b_ in ACCTS.values(): b_.test_check=lambda tid: REG.recheck(tid,S.get('price'))     # 9.9.8: a real route's own test, recomputed at the price now
    for b_ in ACCTS.values(): b_.fill_audit_fn=lambda: S.get('fill_audit')                  # V0.11 stage 1 (H61): the fill audit for the paper ladders' fill model
_hook_tests()
def scen_signals(r7):
    """V7's signals of today for the paper run: the core target of the decision day and the range buy placed in this window (its level, its
    size as a share of the twin's value, its holding days). From the main account's twin when it has one, else from the paper V7."""
    tw=((LVB.plan or {}).get('twin') or {}) if LVB else {}; out=dict(t=time.time())
    tg=tw.get('v7_target'); day=tw.get('v7_day') or tw.get('decision_day'); b=tw.get('bid') or {}; tv=tw.get('value')
    if tg is None and r7 is not None:
        try: t_=r7['days'].target.dropna(); tg=float(t_.iloc[-1]); day=str(t_.index[-1].date())
        except Exception: pass
        o_=r7.get('order') or {}; b=dict(state=o_.get('state'),level=o_.get('level'),notional=o_.get('notional'),placed=o_.get('placed_or_filled'),hold_days=(o_.get('setting') or {}).get('hold_days'))
        try: tv=float(r7['days'].value.dropna().iloc[-1])
        except Exception: tv=None
    out.update(day=day,target=tg)
    if b.get('state')==1 and b.get('level') and b.get('notional') and tv:
        out['bid']=dict(key=str(b.get('placed')),level=float(b['level']),frac=float(b['notional'])/float(tv),hold_days=int(b.get('hold_days') or 2),t=time.time())
    return out
def bot_of(path,b=None):
    n_=_q(path,'acct') or (b or {}).get('acct') or 'main'; return ACCTS.get(n_)
def base_files():
    h=sorted(f for f in os.listdir(f'{HOME}/data/historical') if f.endswith('.csv.gz'))[-1]; u=sorted(f for f in os.listdir(f'{HOME}/data/updates') if 'latest' in f)[-1]
    return f'{HOME}/data/historical/{h}',f'{HOME}/data/updates/{u}'
def load_base():
    h,u=base_files()
    return M.load(NS(hist=h,latest=u,cut=None))
SLD={}
def stream_base():
    """V0.11 stage 1, batch F3 (FB-14, engine_safety.stream_load, default on): the minute history read in chunks straight into the one buffer
    (mergebuf.stream): the same buffer, to the last bit, as merge_base(load_base()) without the frozen loader's 4-5 full copies at the start.
    None (the old way, said in the log) when the switches of the buffer are off or the files are not in the shape it reads exactly."""
    if not (ES('merge_view') and ES('merge_fast')): return None
    t0_=time.time()
    try: b_=MGB.stream(base_files())
    except Exception as e_: SLD.update(ok=False,why=f'{type(e_).__name__}'); log('stream load failed, the old way:',type(e_).__name__); return None
    if not b_.ok: SLD.update(ok=False,why=b_.why); log('stream load off for this run (the old way):',b_.why); return None
    MBUF['buf']=b_; SLD.update(ok=True,secs=round(time.time()-t0_,1),mb=round(b_.arr.nbytes/2**20),minutes=b_.nb)
    log('loaded',b_.nb,'minutes; merge view on: read straight into one buffer of',b_.cap,'minutes,',SLD['mb'],'MB, in',SLD['secs'],'s (stream load)'); return b_.base
MFL=[0]
MGC={}
def _m0_sorted(m0):
    k_=(id(m0),len(m0))
    if MGC.get('k')!=k_: ix_=m0.index; MGC.update(k=k_,ok=bool(ix_.is_monotonic_increasing and ix_.is_unique))
    return MGC['ok']
BARS0=M.bars                                           # the frozen bar builder, as loaded
if ES('bar_cache'):                                    # 9.9.16: the engine's own calls go through the cache (barcache.py); the frozen file is not touched
    BARC=BCH.Bars(BARS0,log=lambda *a: log(*a)); M.bars=BARC
else: BARC=None
MBUF={'buf':None,'lock':threading.Lock()}
def merge_base(m0):
    """9.9.12: the loaded base moved into the one buffer (mergebuf.py); returns the frame to pass to merged() from now on (a view of the
    buffer), or m0 itself when the switch is off or the base does not meet the buffer's conditions."""
    if not (ES('merge_view') and ES('merge_fast')): return m0
    b_=MGB.Buf(m0)
    if not b_.ok: log('merge view off for this run:',b_.why); return m0
    MBUF['buf']=b_; log('merge view on: one buffer of',b_.cap,'minutes,',round(b_.arr.nbytes/2**20),'MB'); return b_.base
def merge_base_plain(b_):
    """The base as it was loaded, as its own frame (only for a bar the buffer cannot serve)."""
    with MBUF['lock']:
        a_=b_.arr[:b_.nb].copy()
        if b_.lo is not None: a_[b_.lo:]=b_.orig
    ix_=b_.frame.index[:b_.nb]
    if len(b_.gaps): k_=np.ones(b_.nb,dtype=bool); k_[b_.gaps]=False; a_=a_[k_]; ix_=ix_[k_]      # 9.9.16: the base as loaded, with its holes
    return pd.DataFrame(a_,index=ix_,columns=MGB.COLS)
def merged(m0,until):
    """The minute history (m0, loaded once) and the live minutes, up to until. 9.9.4 (engine_safety.merge_fast): one copy of the history
    instead of four or five (boolean masks, drop of duplicates, sort, cut); the same frame (300 random cases equal to the last bit, tests/
    test_v994.py). On a real install with 4 GB of memory this step took 40 to 130 seconds of every 5-minute bar."""
    if not ES('merge_fast'): return merged_full(m0,until)
    U=pd.Timestamp(until,unit='s',tz='UTC')
    with LOT: rows=sorted(v for k,v in live.items() if k<until)
    b_=MBUF.get('buf')
    if b_ is not None and m0 is b_.base:                 # 9.9.12 (engine_safety.merge_view): one buffer, the bar's frame is a view of it
        try:
            with MBUF['lock']: r_=b_.merged(rows,U)
        except Exception: r_=None; log('merge view',traceback.format_exc()[-300:])
        if r_ is not None:
            MFL[0]=r_[1]
            if r_[1]: S['gaps']=r_[1]
            return r_[0]
        MBUF['fallbacks']=MBUF.get('fallbacks',0)+1
        if MBUF['fallbacks'] in (1,10,100): log('merge view: this bar went the old way (a copy)',MBUF['fallbacks'])
        m0=merge_base_plain(b_)
    if not _m0_sorted(m0): return merged_full(m0,until,rows)
    if not rows: return m0.iloc[:int(m0.index.searchsorted(U))].copy()
    d=pd.DataFrame(rows,columns=['timestamp','open','high','low','close','volume']); d.index=pd.to_datetime(d.pop('timestamp'),unit='s',utc=True); d=d.astype('float64')
    if not (d.index.is_monotonic_increasing and d.index.is_unique): return merged_full(m0,until,rows)
    m=pd.concat([m0.iloc[:int(m0.index.searchsorted(d.index[0]))],d])        # the head is strictly before d; both unique and sorted
    n_=int(m.index.searchsorted(U))
    if n_<len(m): m=m.iloc[:n_]
    a_=m.index.asi8; st_=MGB.ticks(60,m.index.unit)      # 9.9.12: Timedelta.value is always nanoseconds, so with an index in seconds this check never passed and every bar went through _fill_gaps
    if len(a_) and (a_[-1]-a_[0])%st_==0 and (a_[-1]-a_[0])//st_+1==len(a_) and not np.any((a_-a_[0])%st_):
        MFL[0]=0; return m                                                 # every minute there: no gap to fill
    return _fill_gaps(m)
def _fill_gaps(m):
    full=pd.date_range(m.index[0],m.index[-1],freq='1min'); miss=full.difference(m.index)
    MFL[0]=int(len(miss))                              # 9.9.3: flat minutes of this bar, for the data-quality record
    if len(miss):
        S['gaps']=int(len(miss)); r=m.reindex(full); c=r.close.ffill(); r['close']=c
        for col in('open','high','low'): r[col]=r[col].fillna(c)
        r['volume']=r.volume.fillna(0.0); m=r
    return m
def merged_full(m0,until,rows=None):
    """The 9.9.3 merge, unchanged (merge_fast off, or a history that is not sorted and unique)."""
    if rows is None:
        with LOT: rows=sorted(v for k,v in live.items() if k<until)
    if not rows: return m0[m0.index<pd.Timestamp(until,unit='s',tz='UTC')]
    d=pd.DataFrame(rows,columns=['timestamp','open','high','low','close','volume']); d.index=pd.to_datetime(d.pop('timestamp'),unit='s',utc=True); d=d.astype('float64')
    m=pd.concat([m0[m0.index<d.index[0]],d]);m=m[~m.index.duplicated(keep='last')].sort_index();m=m[m.index<pd.Timestamp(until,unit='s',tz='UTC')]
    return _fill_gaps(m)
CMF=f'{HOME}/frozen/cm_btc.csv'; CML=f'{HOME}/data/collect/cm_live.csv'; OCKF=f'{HOME}/state/onchain_check.json'
CM_FEAT=('CapMVRVCur','AdrActCnt','HashRate','TxTfrCnt','FlowInExNtv','FlowOutExNtv','SplyCur')      # what the frozen features read
OCK={'busy':False,'res':None,'reprep':False,'info':None}
def cm_frozen():
    cm=pd.read_csv(CMF,parse_dates=['time']).set_index('time'); cm.index=cm.index.tz_localize('UTC'); return cm
def cm_live_frame():
    """The collector's Coin Metrics file (data/collect/cm_live.csv), indexed like the frozen file; None when there is none."""
    if not os.path.exists(CML): return None
    d=pd.read_csv(CML)
    if not len(d) or 'time' not in d.columns: return None
    d.index=pd.to_datetime(d.pop('time').astype(str).str[:10],utc=True); d=d[~d.index.duplicated(keep='last')].sort_index()
    for c_ in d.columns: d[c_]=pd.to_numeric(d[c_],errors='coerce')
    return d
def cm_overlap_key(cm,lv):
    """What the consistency check depends on: the frozen file's signature line and cm_live's rows inside the frozen file's dates."""
    ov=lv[lv.index<=cm.index.max()]; h=hashlib.sha256(pd.util.hash_pandas_object(ov[[c_ for c_ in CM_FEAT if c_ in ov.columns]],index=True).values.tobytes()).hexdigest()[:16]
    return f'{os.path.getsize(CMF)}:{len(ov)}:{h}:{int(DQF("onchain_check_days",0) or 0)}'
def cm_merge(cm,lv):
    """Option A (stage 1.1): the frozen rows unchanged, then cm_live's rows after the frozen file's last row (only the columns it has;
    the rest stays empty there, as it is today for every column)."""
    tail=lv[lv.index>cm.index.max()]; tail=tail[[c_ for c_ in cm.columns if c_ in tail.columns]]
    return pd.concat([cm,tail]).sort_index() if len(tail) else cm
def cm_tail(cm,cm0,days=60):
    """9.9.5: {date: [values]} of the merged rows after the frozen file's last row (the last `days`), rounded to 10 significant digits."""
    try:
        t_=cm[cm.index>cm0.index.max()]; t_=t_[[c_ for c_ in CM_FEAT if c_ in t_.columns]].iloc[-days:]
        return {str(i_.date()):[None if not np.isfinite(v_) else float(f'{v_:.10g}') for v_ in r_] for i_,r_ in zip(t_.index,t_.values.astype(float))}
    except Exception: return {}
OCUF=f'{HOME}/state/onchain_used.json'
OC_SRC_HE={'frozen':'הקובץ הקפוא בלבד (אחרי סופו הליבה במצב מופחת)','frozen+cm_live':'הקובץ הקפוא ואחריו נתונים חיים מ-Coin Metrics'}
def oc_note_change(pr_):
    """9.9.5 (engine_safety.onchain_expected_change): the paper accounts replay their whole history every bar, and compare it with the ledger
    of the bar before; any past decision that differs raised '⚠️ N החלטות קודמות של V7 השתנו. לבדוק את הנתונים'. When the on-chain data the
    core reads changes on purpose (the source moves between the frozen file and frozen + cm_live, or Coin Metrics revises recent days that
    were already used), the past core targets are recomputed with the new values and those differences are expected. Here: the source and
    the merged tail of this prep against the ones saved by the previous prep (state/onchain_used.json; none = 'frozen', as every version
    before 9.9.5 ran by default). On a change, OCK['expect'] makes the next history block send one informational note instead of the alarms."""
    with OC_LOCK: return _oc_note_change(pr_)
def _oc_note_change(pr_):
    oc=(pr_ or {}).get('onchain') or {}; cur=dict(source=oc.get('source'),tail=OCK.get('tail') if oc.get('source')=='frozen+cm_live' else {},day=(pr_ or {}).get('day'),t=dt.datetime.now(dt.timezone.utc).isoformat()[:19])
    try: old=json.load(open(OCUF,encoding='utf-8'))
    except Exception: old=None
    if not isinstance(old,dict):
        # no record (the first 9.9.5 start): the check file exists only where live on-chain was on before, so that is what ran; otherwise frozen
        r0_=None
        try: r0_=json.load(open(OCKF,encoding='utf-8'))
        except Exception: pass
        old=dict(source='frozen+cm_live' if (isinstance(r0_,dict) and r0_.get('ok') and not (MIGR995 or {}).get('changed')) else 'frozen',tail=None)
    why=None
    if old.get('source')!=cur['source']: why=f"מקור נתוני ה-on-chain של הליבה השתנה: מ{OC_SRC_HE.get(old.get('source'),old.get('source'))} ל{OC_SRC_HE.get(cur['source'],cur['source'])}"
    elif old.get('tail') is not None:
        ot_=old.get('tail') or {}; ct_=cur['tail'] or {}; od_=old.get('day')
        # the core reads on-chain one day late (features: cm.shift(1)) and day D's decision trades at D+1 00:05, so the decisions up to the
        # previous prep (day od_) read on-chain days up to od_-2 only; a newer day (the normal daily arrival, or a part-filled row that fills
        # in) changed no past decision. One exception: D's harvest gate at the new day's 00:00 bar read od_-1 (not in yet); that bar is left
        # out of D's comparison at the daily prep (engine_safety.d_newday_bar)
        try: lim_=(pd.Timestamp(od_)-pd.Timedelta(days=OC_LAG_DAYS)).strftime('%Y-%m-%d') if od_ else None
        except Exception: lim_=None
        ch_=sorted(d_ for d_,v_ in ot_.items() if d_ in ct_ and ct_[d_]!=v_ and lim_ and d_<=lim_)
        late_=sorted(d_ for d_ in ct_ if d_ not in ot_ and lim_ and d_<=lim_ and (not ot_ or d_>=min(ot_)))     # a day missing at the last prep that came in later
        if ch_ or late_: why=f'Coin Metrics עדכן או השלים נתונים של {len(ch_)+len(late_)} ימים שכבר שימשו ({min(ch_+late_)} עד {max(ch_+late_)})'
    if why and ES('onchain_expected_change'):
        # new_day: found by the prep that opened a new decision day, so today's real core target is already computed with the new data;
        # otherwise (a source switch during the day) the real core keeps today's target and takes the new data at the next daily decision
        OCK['expect']=dict(why=why,t=cur['t'],t0=time.time(),t_last=time.time(),run_s=0.,pending=list(OC_ACCTS),new_day=(old.get('day')!=cur['day']) if old.get('day') else None,day=cur['day'])
        log('on-chain data changed on purpose:',why)
    OCK['prep_day']=cur['day']                     # the decision day of the last prep (the note's wording is chosen when it is sent)
    if OCK.get('expect'): cur['expect']=OCK['expect']
    cur['changed_t']=cur['t'] if why else old.get('changed_t'); OCK['basis']=cur['changed_t']      # the real account's gap to its twin is re-based at this moment
    try: wjson(OCUF,cur)
    except Exception: pass
    return why
OC_ACCTS=('V7','V6','V5','V4','V3','D','ctrl','v8','s1')
OC_LAG_DAYS=2                # on-chain day D first reaches a traded decision at D+2 00:05 (shift(1) in the features, then the next day's trade)
def oc_restore():
    """9.9.5: an expectation recorded by a prep whose bar did not finish (the window closed, a crash) comes back after the restart.
    Its time limit starts again now: what counts is the time this process ran, not how long the PC was off."""
    try:
        u_=json.load(open(OCUF,encoding='utf-8')); x_=u_.get('expect'); OCK['basis']=u_.get('changed_t')
        if isinstance(x_,dict) and x_.get('pending'):
            x_.update(t0=time.time(),t_last=time.time(),run_s=0.); OCK['expect']=x_; log('on-chain change still expected from before the restart:',x_.get('why'))
    except Exception: pass
def oc_expected(acct=None):
    """9.9.5: True while the on-chain change that oc_note_change recorded is still expected for this account (any account when None)."""
    x_=OCK.get('expect')
    return bool(x_) and bool(ES('onchain_expected_change')) and (acct is None or acct in (x_.get('pending') or ()))
OC_EXPECT_MAX_S=6*3600       # an account that has not run its comparison within this time (the swing account runs every 4 hours) expects no more
OC_RUN_STEP_MAX_S=600        # run time: at most this much is counted from one bar to the next (a sleep or hibernation of the PC is not run time)
OC_LOCK=threading.RLock()    # the swing account runs in its own thread: the expectation and its file change under this lock
def _oc_save_expect(x_):
    try:
        u_=json.load(open(OCUF,encoding='utf-8'))
        if u_.get('expect')!=x_: u_['expect']=x_; wjson(OCUF,u_)
    except Exception: pass
def oc_consume(acct):
    """9.9.5: this account ran its comparison with the new data: it no longer expects the change. The record ends with the last account.
    The time limit is not checked here (only by oc_expire, at the start of a bar), so one account's consume never ends the others' expectation
    in the middle of a bar."""
    with OC_LOCK:
        x_=OCK.get('expect')
        if not x_: return
        if acct in (x_.get('pending') or []): x_['pending']=[a_ for a_ in x_['pending'] if a_!=acct]
        if not x_.get('pending'): OCK.pop('expect',None); x_=None
        _oc_save_expect(x_)
def oc_expire():
    """9.9.5: at the start of a bar: an expectation older than OC_EXPECT_MAX_S of this process's run time ends for every account left.
    Run time is added bar by bar, at most OC_RUN_STEP_MAX_S each time, so hours the PC slept with the bot open do not count."""
    with OC_LOCK:
        x_=OCK.get('expect')
        if not x_: return
        now_=time.time(); last_=float(x_.get('t_last') or x_.get('t0') or now_)
        x_['run_s']=float(x_.get('run_s') or 0.)+min(max(now_-last_,0.),OC_RUN_STEP_MAX_S); x_['t_last']=now_
        if x_['run_s']>OC_EXPECT_MAX_S:
            log('on-chain change: no longer expected by',x_.get('pending')); OCK.pop('expect',None); _oc_save_expect(None)
def oc_expected_note(counts,exp_=None):
    """9.9.5: the one informational note that replaces the integrity alarms of V7..D after an on-chain change. An account whose comparison did
    not run this bar (its block failed, or no ledger yet: ch None) keeps expecting it, up to OC_EXPECT_MAX_S; the record is saved each time."""
    with OC_LOCK: return _oc_expected_note(counts,exp_)
def _oc_expected_note(counts,exp_=None):
    ex_=OCK.get('expect') or {}; exp_=set(exp_ if exp_ is not None else [k_ for k_,_ in counts if oc_expected(k_)])
    n_=[f'{k_}: {v_ if v_!=-1 else "מספר הפעולות"}' for k_,v_ in counts if v_ not in (None,0) and k_ in exp_]; t_=None
    if n_:
        ex_.setdefault('changed',[]); ex_['changed']=list(ex_['changed'])+n_
        nd_=ex_.get('new_day')
        if ex_.get('day') and OCK.get('prep_day') and OCK['prep_day']!=ex_['day']: nd_=True       # a new decision day since (a restart the next day)
        t_=('ℹ️ '+(ex_.get('why') or 'נתוני ה-on-chain השתנו')+'. ההיסטוריה של חשבונות הנייר חושבה מחדש עם הנתונים האלה, ולכן החלטות עבר השתנו ('+', '.join(n_)+
            '). זה צפוי, פעם אחת, ואינו תקלה. בכסף האמיתי עסקאות שבוצעו לא משתנות; '+
            ('יעד הליבה של הכסף האמיתי להיום (מ-00:05 UTC) כבר מחושב עם הנתונים המעודכנים.' if nd_ else
             'יעד הליבה שהכסף האמיתי כבר קבע להיום נשאר, ועובר לנתונים המעודכנים בהחלטה היומית הבאה (00:05 UTC הקרוב). חשבון אמיתי שיופעל או יחודש לפני כן מקבל את היעד החדש מיד.' if nd_ is False else
             'יעד הליבה של הכסף האמיתי עובר לנתונים המעודכנים בהחלטה היומית הראשונה שמחושבת איתם (ב-00:05 UTC).'))
        tg(t_); set_(onchain_change=dict(t=ex_.get('t'),why=ex_.get('why'),changed=list(ex_['changed']))); log('on-chain change note',n_)
    else: log('on-chain change: no replayed history changed this bar')
    for k_,v_ in counts:
        if v_ is not None and k_ in exp_: oc_consume(k_)
    return t_
import ledgercheck as LCK          # V0.11 stage 1 (FB-2): the paper accounts' integrity check, truthful (see ledgercheck.py for the root cause)
ICMP={}; IINFO={}; IALARM=('V7','V6','V5','V4','V3','D')
def ledger_changed(name,prev,new,mode='abs',track=False):
    """V0.11 stage 1 (FB-2, engine_safety.integrity_truthful, default on): the past decisions of a paper account that moved between its last
    ledger and this run (a count, never -1), recorded in state integrity_info, and the count kept as not yet alarmed (ICMP, name -> the
    changes counted since its last alarm line), so its alarm is raised once per comparison and not again from a cached result on the bars
    between its daily runs, and a comparison whose bar stopped before the alarm line (a failure after the paper blocks) is alarmed at the
    next bar's alarm line instead of being lost. Off: stage 0's expression exactly (ledgercheck.legacy: -1 when the new run has fewer rows
    than the old file)."""
    if not ES('integrity_truthful'): return LCK.legacy(prev,new,mode,track)
    r_=LCK.compare(prev,new,mode,track)
    if name in IALARM: ICMP[name]=int(ICMP.get(name) or 0)+int(r_['changed'])
    IINFO[name]=dict(r_,t=time.strftime('%Y-%m-%d %H:%M',time.gmtime()),prep=PPR.get('n'),prev_rows=int(len(prev)),new_rows=int(len(new)))
    try: set_(integrity_info=dict(IINFO))
    except Exception: pass
    # instrumentation for the field report: which account, which preparation (a preparation repeated every bar shows here), what moved and from when
    if r_['changed']: log('integrity',name,f"changed {r_['changed']} (removed {r_['removed']}, added {r_['added']}) from {r_['first']}, old record to {r_['last']}, rows {len(prev)} -> {len(new)}, prep {PPR.get('n')}")
    return int(r_['changed'])
def ledger_prev(name,path,prev,start):
    """V0.11 stage 1 (FB-2): the ledger read when the engine starts, or None when it is not this account's record (ledgercheck.provenance:
    bytes the engine did not write, another start, or rows a lineage merge added): the first run then starts a new comparison, with the
    reason in state integrity_info, instead of an alarm about rows that were never this account's decisions."""
    if prev is None or not ES('integrity_truthful'): return prev
    try: own_,why_=LCK.provenance(HOME,path,start)
    except Exception: return prev
    if own_: return prev
    IINFO[name]=dict(reset=why_,changed=None,t=time.strftime('%Y-%m-%d %H:%M',time.gmtime()))
    try: set_(integrity_info=dict(IINFO))
    except Exception: pass
    log('integrity',name,'the comparison starts again:',why_); return None
def ledger_stamp(path,start,rows):
    """V0.11 stage 1 (FB-2): the ledger the engine has just written, stamped (state/ledger_stamps.json), so a later start knows it as its own"""
    if not ES('integrity_truthful'): return
    try: LCK.stamp(HOME,path,start,rows)
    except Exception: log('ledger stamp',traceback.format_exc()[-200:])
def integrity_alarms(counts,fresh=None):
    """9.9.5: the integrity alarms of V7..D after the history block, one place. counts: ((name, changed decisions or None), ...).
    An account that expects an on-chain change on purpose gets the note instead of its alarm (once its comparison ran); the others as before.
    V0.11 stage 1 (FB-2): fresh = the comparisons not yet alarmed (ICMP: name -> changes counted since its last alarm line, under
    engine_safety.integrity_truthful). Each is alarmed once, with its own count, and taken out; the others' cached results are not alarmed
    again (stage 0 sent the Telegram alarm and set the error again on every bar between the daily runs). A comparison made in a bar that
    stopped before this line stays in fresh and is alarmed here at the next bar (V4, V5 and V6 report no cached count on that bar)."""
    if fresh is not None: counts=tuple((k_,fresh.pop(k_) if k_ in fresh else None) for k_,v_ in counts)
    exp_={k_ for k_,_ in counts if oc_expected(k_)}
    if exp_: oc_expected_note(counts,exp_)
    for k_,v_ in counts:
        if v_ in (None,0) or k_ in exp_: continue
        if k_=='V6': set_(error='החלטות קודמות של V6 השתנו'); log('V6 integrity',v_); continue
        nm_='' if k_=='D' else f'של {k_} '
        alert('integrity',f'⚠️ {v_} החלטות קודמות {nm_}השתנו. לבדוק את הנתונים.'); set_(error=f'החלטות קודמות {nm_}השתנו')      # V0.11 F4 (FB-15): critical
        _breach(k_,'history',f'{v_} החלטות')          # V0.11 S2D fix round (X3 (b))
def onchain_last(cm):
    x=cm.CapMVRVCur.dropna() if 'CapMVRVCur' in cm.columns else pd.Series(dtype=float); return None if not len(x) else x.index[-1]
def cm_frame():
    """9.9.3 (audit D1, stage 1.1): the on-chain frame prep uses and what it is. data.onchain_live off: the frozen file, as in 9.9.2
    (after its last row the core runs in reduced mode). On (9.9.5: the default): cm_live is merged after the frozen file only while the
    consistency check of the current overlap passed; otherwise the frozen file, in reduced mode, and the info says why.
    9.9.5: the merged rows after the frozen file (the last 60 days, every column the features read) are kept in OCK['tail'], so a later
    prep can tell that Coin Metrics revised days it already used (oc_note_change)."""
    cm=cm_frozen(); now=pd.Timestamp.now(tz='UTC'); info=dict(on=bool(DQF('onchain_live',True)),source='frozen')      # 9.9.5: on by default
    if info['on']:
        try:
            lv=cm_live_frame()
            if lv is None: info['why']='אין עדיין קובץ cm_live.csv מהאוסף'
            else:
                k_=cm_overlap_key(cm,lv); r_=OCK.get('res')
                if r_ is None:
                    try: r_=json.load(open(OCKF,encoding='utf-8')); OCK['res']=r_
                    except Exception: r_=None
                if r_ and r_.get('key')==k_ and r_.get('ok'): cm0_=cm; cm=cm_merge(cm,lv); info.update(source='frozen+cm_live',check=r_); OCK['tail']=cm_tail(cm,cm0_)
                elif r_ and r_.get('key')==k_: info.update(why=f"מבחן ההתאמה נכשל ({r_.get('match_pct')}% מהימים, נדרש 99%)",check=r_)
                else: info.update(why='מבחן ההתאמה עוד לא רץ על החפיפה הנוכחית',need_check=True,key=k_)
        except Exception as e_: info['why']=f'שגיאה בקריאת cm_live: {type(e_).__name__}'
    lt=onchain_last(cm); info['last']=None if lt is None else str(lt.date()); info['age_days']=None if lt is None else int((now.normalize()-lt).days)
    info['mode']='full' if info['age_days'] is not None and info['age_days']<=3 else 'reduced'
    return cm,info
def oc_mode_text(prev,new):
    """9.9.10: the message for a change of the on-chain mode between two preps, or None. full -> reduced: the core lost its live on-chain
    data (its target can drop, 50% -> 25% in the 9.9.5 measurement); reduced -> full: it is back. No message for the first prep."""
    if not prev or not new or not new.get('on'): return None
    a_,b_=prev.get('mode'),new.get('mode')
    if a_=='full' and b_=='reduced':
        return (f"⚠️ הליבה עברה למצב מופחת: נתוני ה-on-chain בני {new.get('age_days')} ימים (אחרון: {new.get('last')}). "
                f"{new.get('why') or 'המקור לא התעדכן'}. היעד של V7 יכול לרדת בגלל זה, לא בגלל השוק. לבדוק את Coin Metrics בדף הנתונים.")
    if a_=='reduced' and b_=='full': return '✅ הליבה חזרה לנתוני on-chain מלאים.'
    return None
def oc_mode_alert(prev,new):
    if not ES('onchain_mode_alert',True): return
    try:
        m_=oc_mode_text(prev,new)
        if m_: log('onchain mode',m_); tg(m_)
    except Exception: pass
def core_E(px,volx,cm,idx,nf=None):
    """The frozen core target of every day (the computation 9.9.2's prep did inline, unchanged). nf: rules.no_value_floor_without_mvrv,
    no floor (75%) and no ceiling (50%) from value_percentile on a day without an MVRV rank (frozen: the 200-day ratio takes its place)."""
    p=PARAM; nf=bool(RUL('no_value_floor_without_mvrv',False)) if nf is None else nf
    F=M.features(px,volx,cm)
    ml,_=M.gal_targets(px,F,p['th'],idx[0].strftime('%Y-%m-%d')); ml=ml.reindex(idx); rule=M.trend_basket(px).reindex(idx)
    E=((rule+ml.fillna(rule))/2*4).round()/4; q=M.value_percentile(F).reindex(idx); qf=q
    if nf: qf=q.where(F['mvrv'].expanding(min_periods=365).rank(pct=True).reindex(idx).notna())
    E=E.where(~(qf<.10),np.maximum(E,.75)); E=E.where(~(qf>.90),np.minimum(E,.5))
    return F,ml,rule,q,E
def px_of(d,cm,idx):
    pre=cm.PriceUSD.dropna(); pre=pre[pre.index<idx[0]]
    return pd.concat([pre,d.close]),pd.concat([pd.Series(np.nan,index=pre.index),d.volume])
def onchain_check(d,lv=None,cm=None):
    """9.9.3 (stage 1.1, the plan's acceptance test): over the days where both the frozen file and cm_live have MVRV, the confirmed core
    target (confirm 5) computed with the frozen rows against the one computed with cm_live's rows in their place (cm_live's columns; the
    columns it does not carry are empty, as they will be after the frozen file). Passes at >= 99% equal days."""
    t0=time.time(); cm=cm if cm is not None else cm_frozen(); lv=lv if lv is not None else cm_live_frame(); idx=d.index
    if lv is None: return dict(ok=False,error='אין cm_live.csv')
    both=cm.index.intersection(lv.index); both=both[cm.CapMVRVCur.reindex(both).notna().values&lv.CapMVRVCur.reindex(both).notna().values] if 'CapMVRVCur' in lv.columns else both[:0]
    nd=int(DQF('onchain_check_days',0) or 0)
    if nd>0: both=both[-nd:]
    if len(both)<30: return dict(ok=False,error=f'חפיפה קצרה מדי ({len(both)} ימים)',key=cm_overlap_key(cm,lv),n_days=int(len(both)))
    alt=cm.copy(); cols=[c_ for c_ in alt.columns if c_!='PriceUSD']; alt.loc[both,cols]=np.nan
    have=[c_ for c_ in CM_FEAT if c_ in lv.columns]; alt.loc[both,have]=lv.loc[both,have].values
    px,volx=px_of(d,cm,idx); out={}
    for nm_,c_ in (('frozen',cm),('cm_live',alt)): out[nm_]=pd.Series(V.confirm(core_E(px,volx,c_,idx,nf=False)[4],5).values,index=idx)
    days=idx[idx.isin(both)]; a_=out['frozen'].reindex(days); b_=out['cm_live'].reindex(days)
    eq=((a_==b_)|(a_.isna()&b_.isna())); n=int(len(days)); pct=round(float(eq.mean()*100),2) if n else 0.
    return dict(ok=bool(n>=30 and pct>=99.),match_pct=pct,n_days=n,first=str(days[0].date()) if n else None,last=str(days[-1].date()) if n else None,
                differ=[str(x.date()) for x in days[~eq.values]][:40],missing_cols=[c_ for c_ in CM_FEAT if c_ not in lv.columns],key=cm_overlap_key(cm,lv),
                made=dt.datetime.now(dt.timezone.utc).isoformat()[:19],sec=round(time.time()-t0,1))
def onchain_check_job(d):
    if OCK['busy']: return
    OCK['busy']=True
    try:
        was_=bool((OCK.get('info') or {}).get('source')=='frozen+cm_live'); r_=onchain_check(d); wjson(OCKF,r_); OCK.update(res=r_,reprep=bool(r_.get('ok')) or was_); log('on-chain consistency check',{k_:r_.get(k_) for k_ in ('ok','match_pct','n_days','error','sec')})
        tg(f"on-chain: מבחן ההתאמה של cm_live {'עבר' if r_.get('ok') else 'נכשל'} ({r_.get('match_pct')}% מתוך {r_.get('n_days')} ימים). "+('הליבה מקבלת מעכשיו את נתוני ה-on-chain החיים.' if r_.get('ok') else 'הליבה נשארת במצב מופחת.'))
    except Exception: log('on-chain check',traceback.format_exc()[-400:])
    finally: OCK['busy']=False
WALKF=f'{HOME}/state/walk_cache.json'; WALKC={}
def walk_cached(b5,vol5,may5,day,nd,cap_usd,fee,cap,ts):
    """V0.03 (engine_safety.prep_walk_cache; the engine that computes only what is new): D's harvest choice of every year comes from
    the years before it only, so within one year the frozen harvest_walk gives the same choices every day (checked on the real minutes:
    the same with the history cut on 10.6, 20.11 and 8.12.2026). It is computed once a year (or when the fee, the capital, the cap or
    the start change), not in every daily prep: about 27 seconds of the prep on the build machine, more on a small one."""
    if not ES('prep_walk_cache'): return M.harvest_walk(b5,vol5,may5,day,nd,cap_usd,fee,cap,ts)
    key_=f"{int(b5.index[-1].year)}|{float(fee):.6f}|{float(cap_usd):.4f}|{float(cap):.4f}|{pd.Timestamp(ts).isoformat()}|{int(b5.index[0].value)}"
    if not WALKC:
        try: WALKC.update(json.load(open(WALKF,encoding='utf-8')))
        except Exception: pass
    if WALKC.get('key')==key_ and WALKC.get('choices') is not None: return None,[tuple(x_) for x_ in WALKC['choices']]
    r_=M.harvest_walk(b5,vol5,may5,day,nd,cap_usd,fee,cap,ts)
    try: WALKC.clear(); WALKC.update(key=key_,choices=[[int(v_) if i_==0 else float(v_) for i_,v_ in enumerate(x_)] for x_ in r_[1]],made=time.strftime('%Y-%m-%d %H:%M')); wjson(WALKF,WALKC)
    except Exception: pass
    return r_
def prep(m,start):
    p=PARAM; d=M.bars(m,'1D'); d.index=d.index-pd.Timedelta(days=1); idx=d.index
    cm,oci=cm_frame(); oc_mode_alert(OCK.get('info'),oci); OCK['info']=oci; OCK['cm_used']=cm if oci.get('source')=='frozen+cm_live' else None; OCK['prep_t']=time.time()      # 9.9.5: for the reconcile
    px,volx=px_of(d,cm,idx); F,ml,rule,q,E=core_E(px,volx,cm,idx)
    E0=E.copy(); ts=pd.Timestamp(start,tz='UTC'); E[E.index<ts]=np.nan
    lr=np.log(d.close).diff(); vol=lr.rolling(30,min_periods=30).std(); may=d.close/d.close.rolling(200,min_periods=200).mean()
    b5=M.bars(m,'5min'); dt_=idx+pd.Timedelta(days=1); vol5=pd.Series(vol.values,index=dt_).reindex(b5.index,method='ffill').values; may5=pd.Series(may.values,index=dt_).reindex(b5.index,method='ffill').values
    day=np.clip(np.searchsorted(idx.values,(b5.index-pd.Timedelta(seconds=1)).floor('D').values),0,len(idx)-1)
    _,choices=walk_cached(b5,vol5,may5,day,len(idx),p['capital']/2,p['fee'],p['cap'],ts)
    g=M.meta_gate(d,F,idx[0].strftime('%Y-%m-%d'),p['gate'])
    hv=None
    try: hv=harvest_params(b5,vol5,may5,day,len(idx))
    except Exception: log('harvest params',traceback.format_exc()[-400:])
    return dict(day=str(idx[-1].date()),px=px,d=d,ml=ml,rule=rule,q=q,E=E,E0=E0,vol=vol,g=g,choices=choices,ts=ts,idx_end=idx[-1],hv=hv,onchain=oci)
HVP=f'{HOME}/state/harvest_params.json'
def harvest_fee():
    try:
        r_=((LVB.fee_model() if LVB else None) or {}).get('rate'); return float(r_) if r_ is not None else .0025      # V0.02: a measured 0 stays 0
    except Exception: return .0025
def harvest_params(b5,vol5,may5,day,nd):
    """8.1: the range-harvest sleeve's k, m, widen for this year, re-chosen by the frozen harvest_walk at the account's fee from earlier years
    only. They change once a year, so the result is kept in state/harvest_params.json and computed again only for a new year or fee."""
    y=int(b5.index[-1].year); fee=round(harvest_fee(),5)
    try:
        c=json.load(open(HVP,encoding='utf-8'))
        if int(c.get('year'))==y and abs(float(c.get('fee'))-fee)<1e-9: return c
    except Exception: pass
    t0=time.time(); _,ch=M.harvest_walk(b5,vol5,may5,day,nd,500.,fee,.1,b5.index[-1])
    row=[x for x in ch if int(x[0])==y]; row=row[-1] if row else None
    c=dict(year=y,fee=fee,k=float(row[1]) if row else HV.DEFAULT_PARAMS['k'],m=float(row[2]) if row else HV.DEFAULT_PARAMS['m'],vmax=float(row[3]) if row else 99.,
           widen=float(row[4]) if row else HV.DEFAULT_PARAMS['widen'],choices=[[float(v) for v in x] for x in ch],made=time.strftime('%Y-%m-%d %H:%M'),sec=round(time.time()-t0,1))
    wjson(HVP,c); log(f'harvest params {y} at fee {fee}: k {c["k"]} m {c["m"]} widen {c["widen"]} ({c["sec"]}s)'); return c
def harvest_inputs(pr):
    """What the harvest sleeve needs now: the 30-day volatility and the frozen gate known at the last completed daily close, and this year's k, m, widen."""
    try:
        d=pr['d']; now=pd.Timestamp.now(tz='UTC'); ok=(d.index+pd.Timedelta(days=1))<=now
        vol=pr['vol'][ok].dropna(); g=pr['g'].reindex(d.index)[ok].ffill()
        hv=pr.get('hv') or dict(HV.DEFAULT_PARAMS,year=now.year,fee=.0025,src='default')
        return dict(vol=float(vol.iloc[-1]) if len(vol) else None,gate=bool(g.iloc[-1]) if len(g) and g.iloc[-1]==g.iloc[-1] else True,k=float(hv['k']),m=float(hv['m']),widen=float(hv['widen']),
                    year=hv.get('year'),fee=hv.get('fee'),vol_day=str(vol.index[-1].date()) if len(vol) else None,params_made=hv.get('made'))
    except Exception:
        log('harvest inputs',traceback.format_exc()[-300:]); return None
def decide(m,pr):
    p=PARAM; d=M.bars(m,'1D'); d.index=d.index-pd.Timedelta(days=1); idx=d.index; dt_=idx+pd.Timedelta(days=1); b5=M.bars(m,'5min'); n=len(b5)
    vol=np.log(d.close).diff().rolling(30,min_periods=30).std(); vol5=pd.Series(vol.values,index=dt_).reindex(b5.index,method='ffill').values
    day=np.clip(np.searchsorted(idx.values,(b5.index-pd.Timedelta(seconds=1)).floor('D').values),0,len(idx)-1)
    ks,ms,ws=[np.full(n,x) for x in (M.DEFAULT[0],M.DEFAULT[1],M.DEFAULT[3])]
    for y,kk,mm,vv,ww in pr['choices']:
        c=int(np.searchsorted(b5.index,pd.Timestamp(f'{y}-01-01',tz='UTC'))); ks[c:],ms[c:],ws[c:]=kk,mm,ww
    gate=pd.Series(pr['g'].reindex(idx).ffill().fillna(True).values,index=dt_).reindex(b5.index,method='ffill').fillna(True).values.astype(bool)
    E5=pd.Series(pr['E'].reindex(idx).values,index=dt_).reindex(b5.index,method='ffill').values
    newday=np.r_[True,day[1:]!=day[:-1]]; Vd=pd.Series(d.volume.values,index=dt_).reindex(b5.index,method='ffill').fillna(0).values
    s=int(np.searchsorted(b5.index,pr['ts']))
    r=M.unified(b5.high.values,b5.low.values,b5.close.values,b5.volume.values,Vd,vol5,E5,newday,gate,day,s,n,ks,ms,ws,20,p['fee'],p['slip'],.0005,p['cap'],p['capd'],.5,len(idx),p['capital'])
    eq,pn,h,nl,ent,t0,qty,et,es,ep,qq,tr=r
    led=pd.DataFrame({'time':b5.index[et.astype(int)] if len(et) else pd.DatetimeIndex([],tz='UTC'),'track':np.where(tr==0,'GAL','HARVEST'),'side':np.where(es>0,'BUY','SELL'),'price':ep,'btc':qq}); led['usd']=led.price*led.btc
    return led.sort_values(['time','track','side','price','btc'],kind='mergesort').reset_index(drop=True),len(pn),int(nl)
def light_I(m,pr):
    # the light inputs that the frozen core path reads
    d=M.bars(m,'1D'); d.index=d.index-pd.Timedelta(days=1); idx=d.index; dt_=idx+pd.Timedelta(days=1); b5=M.bars(m,'5min'); day=np.clip(np.searchsorted(idx.values,(b5.index-pd.Timedelta(seconds=1)).floor('D').values),0,len(idx)-1)
    Vd=pd.Series(d.volume.values,index=dt_).reindex(b5.index,method='ffill').fillna(0).values; qt=b5.index.year.values*4+b5.index.quarter.values
    return dict(idx=idx,dt=dt_,b5=b5,E0=pr['E0'].reindex(idx),Vd=Vd,newday=np.r_[True,day[1:]!=day[:-1]],quarter=np.r_[False,qt[1:]!=qt[:-1]],day=day,P={},size=None)
# V0.11 stage 1, batch F3 (FB-12, engine_safety.forecast_cache, default on). Field report: 'forecast' took 226 s of one bar's money step. The
# frozen V4 range forecast W4.forecast(b5,'1d') is a walk-forward over every day since the first minute, made again on every 5-minute bar,
# although it depends only on the bars up to the first bar of the day's window (window(), features() and the fit read nothing later): within
# a day only the open window's last bar number (t1) moves. It is kept here and only t1 is set; a new day, or any change in the bars up to the
# day's first bar (a gap filled, a minute corrected: a hash of them), computes it again. Every engine_safety.forecast_check_n-th reuse is
# computed in full and compared to the last bit; a difference switches the cache off for the run (logged). (Its 226 s were mostly waiting:
# health.py, the research gate.) Off: W4.forecast on every bar (stage 0). tests/test_v011_f3.py FB-12a, b: the frame and the real-money twin's
# core target are bit-identical.
FC1={'key':None,'F':None,'off':False,'n':0,'stats':dict(fast=0,full=0,checks=0,mismatch=0)}
def _fc_key(b5):
    n_=len(b5); kt_=W4._keys(b5.index[max(0,n_-600):],'1d'); j_=np.flatnonzero(kt_[1:]!=kt_[:-1])      # the day's first bar, from the last 600 bars
    if len(j_): e_=max(0,n_-600)+int(j_[-1])+2
    else: k_=W4._keys(b5.index,'1d'); e_=int(np.flatnonzero(np.r_[True,k_[1:]!=k_[:-1]])[-1])+1      # no day turn in them: from all of them
    h_=hashlib.blake2b(digest_size=16)
    h_.update(np.ascontiguousarray(b5.index.asi8[:e_]))
    for c_ in ('high','low','close'): h_.update(np.ascontiguousarray(b5[c_].to_numpy(dtype='float64')[:e_]))
    return (str(b5.index.dtype),e_,h_.hexdigest())
def forecast_1d(b5):
    """W4.forecast(b5,'1d'), the same frame, made again only when a day's window or its bars changed (FC1 above)"""
    if not ES('forecast_cache',True) or FC1['off']: return W4.forecast(b5,'1d')
    try: key_=_fc_key(b5)
    except Exception: return W4.forecast(b5,'1d')
    if FC1['key']==key_ and FC1['F'] is not None:
        F_=FC1['F'].copy(); F_.iat[-1,F_.columns.get_loc('t1')]=len(b5)-1; FC1['n']+=1; FC1['stats']['fast']+=1
        nchk_=int(ES('forecast_check_n',36) or 0)
        if nchk_>0 and FC1['n']%nchk_==0:
            full_=W4.forecast(b5,'1d'); FC1['stats']['checks']+=1
            try: pd.testing.assert_frame_equal(F_,full_,check_exact=True,check_freq=False)
            except AssertionError as e_:
                FC1['stats']['mismatch']+=1; FC1['off']=True; log('forecast cache: differs from the full forecast, off for this run',str(e_)[:200]); return full_
        return F_
    F_=W4.forecast(b5,'1d'); FC1.update(key=key_,F=F_.copy(),n=0); FC1['stats']['full']+=1; return F_
def decide_v3(m,pr,start,I_=None):
    # the same call as the frozen V3 command line, profile core
    return V.simulate(I_ if I_ is not None else light_I(m,pr),start=start,capital=PARAM['capital'],**V.PROFILES['core'])
def decide_v5(m,pr,start,I_,F):
    # the same call as the frozen V5 command line; replaying the candidates once a day is enough, because only trips closed before the quarter count
    if 'v5_trips' not in pr: pr['v5_trips']=W5.replay(W5.Prep(I_,F),W5.CONFIG)
    return W5.simulate(I_,start=start,capital=PARAM['capital'],F=F,trips=pr['v5_trips'])
def decide_v6(m,pr,start,I_,F,monthly=0.):
    # the same call as the frozen V6 command line, with the exchange chosen in config.json and the live 3-month rate
    if EXCH=='binance': t_=pr['v5_trips']
    else:
        if 'v6_trips' not in pr: pr['v6_trips']=W6.replay(W6.Z.Prep(I_,F),EXCH)
        t_=pr['v6_trips']
    return W6.simulate(I_,start=start,capital=PARAM['capital'],F=F,trips=t_,rf=pinned(W6.load_rf(RFX),PINR,start,True),exchange=EXCH,monthly=monthly)
def pinned(s,path,start,ffill,complete=None):
    # inputs that arrive late (the 3-month rate, funding) are written down the first time a day is used and never change after that, so earlier decisions stay fixed
    try:
        o=pd.read_csv(path); old=pd.Series(o.v.values,index=pd.to_datetime(o.d,utc=True))
    except Exception: old=pd.Series(dtype=float)
    days=pd.date_range(pd.Timestamp(start,tz='UTC'),pd.Timestamp.now(tz='UTC').floor('D')-pd.Timedelta(days=1),freq='D')
    # 8.0: with no data yet (a fresh folder before the collector's first download) nothing is pinned: 7.x pinned zeros forever then
    if len(s)==0 or not isinstance(s.index,pd.DatetimeIndex): return old.sort_index()
    s=s.copy(); s.index=s.index.normalize(); s=s[~s.index.duplicated(keep='last')].sort_index()
    cur=(s.reindex(s.index.union(days)).ffill().reindex(days) if ffill else s.reindex(days))
    if complete is None: cur=cur.fillna(0. if not ffill else np.nan)     # 9.9.3: with 'complete' (funding) a missing day stays unknown
    new=cur[~cur.index.isin(old.index)].dropna()
    if complete is not None and len(new): new=new[np.asarray(complete(new.index),dtype=bool)]
    if len(new):
        old=pd.concat([old,new]).sort_index(); pd.DataFrame({'d':[str(x.date()) for x in old.index],'v':old.values}).to_csv(path,index=False)
    out=s[s.index<pd.Timestamp(start,tz='UTC')]
    return pd.concat([out,old]).sort_index()
def decide_v7(m,pr,start,I_,F,hist=False,**kw):
    # the same call as the frozen V7 command line; funding comes from this computer's own collector
    t_=pr['v5_trips'] if EXCH=='binance' else pr.get('v6_trips') or pr.setdefault('v6_trips',W6.replay(W6.Z.Prep(I_,F),EXCH))
    fu=W7.load_funding(collected=FUNDX); rf=W6.load_rf(RFX); no_rf=kw.pop('no_rf',False)
    if not hist: fu=pinned_funding(fu,PINF,start); rf=pinned(rf,PINR,start,True)
    if no_rf: rf=rf*0.                     # the same frozen V7 rules with no interest on idle cash
    return W7.simulate(I_,start=start,capital=PARAM['capital'],F=F,trips=t_,rf=rf,exchange=EXCH,funding=fu,**kw)
def decide_v7vt(m,pr,start,I_,F,hist=False):
    # V8 candidate: the frozen V7 call with the core target scaled by realized volatility (v8cand.py); everything else identical
    t_=pr['v5_trips'] if EXCH=='binance' else pr.get('v6_trips') or pr.setdefault('v6_trips',W6.replay(W6.Z.Prep(I_,F),EXCH))
    fu=W7.load_funding(collected=FUNDX); rf=W6.load_rf(RFX)
    if not hist: fu=pinned_funding(fu,PINF,start); rf=pinned(rf,PINR,start,True)
    sc,now_sc,rv=V8.scale_bars(pr['d'].close,I_['idx'],I_['day']); rf=rf*0.   # 6.9: challengers earn nothing on idle cash
    r=SIMVT(sc,I_,start=start,capital=PARAM['capital'],F=F,trips=t_,rf=rf,exchange=EXCH,funding=fu); r['vt_scale']=now_sc; r['vt_rv']=rv; return r
SWL=threading.Lock(); CTX4H=[None]
def live_plan(m,pr,I_,F,px,bar,extra=None,risk=None):
    """7.8: a plan for every spot account (each from its own start and capital, at its own fees), and one for each margin account.
    9.9.3 batch C5: risk = {account: the Risk Authority's decision} goes into that account's plan as plan['risk']."""
    labt=None; lab_p_='ok' if X7.get('lab') is not None else 'off'
    try: labt=X7['lab'].targets_now() if X7.get('lab') is not None else []
    except Exception: labt=[]; lab_p_='failed'          # no targets: nothing to buy (V0.11: recorded in the plan's parts)
    if isinstance((extra or {}).get('parts'),dict): extra=dict(extra,parts=dict(extra['parts'],lab=lab_p_))
    ex_of=lambda n_: extra if risk is None else dict(extra or {},risk=risk.get(n_))
    bad_=[]
    for n_,bot in list(ACCTS.items()):
        try: live_plan_one(bot,m,pr,I_,F,px,bar,labt,extra=ex_of(n_))
        except Exception: log('live plan',n_,traceback.format_exc()[-400:]); bad_.append((n_,traceback.format_exc()))
    if MARG:
        tw=((LVB.plan or {}).get('twin') or {}) if LVB else {}; tg_=tw.get('v7_target',tw.get('core_target'))     # 9.9.2: the short window follows V7, never the AI's target
        # V0.11 (S0-14): the main core keeps its target because its on-chain hold could not be read: the short window stays closed (no
        # paper V7 fallback, no day lock made from the reduced target)
        hold_err_=bool(ES('onchain_hold_failsafe',True) and (tw.get('onchain_hold') or {}).get('error') and tw.get('core_target') is None)
        if hold_err_: tg_=None
        elif tg_ is None:
            t3_=(S.get('v7') or {}).get('target'); tg_=None if t3_ is None else float(t3_)/100
        # the decision day's lock comes from the main twin's V7 target. Without a twin (the main account off) the fallback above is the paper
        # V7's newest target, which belongs to the next decision, so it only reads a lock made earlier that day and never makes one (as 9.9.4)
        if not hold_err_: tg_=margin_day_lock(tw.get('v7_day'),tg_) if tw.get('v7_day') else margin_day_lock((pr or {}).get('day'),tg_,create=False)
        sh=[r for r in (labt or []) if r.get('short')]
        for n_,mb in MARG.items():
            try: mb.set_plan(dict(t=str(m.index[-1]),px=px,window=bool(tg_ is not None and tg_<=.25),core_target=tg_,lab=sh,lab_approved_short=bool(sh),**(ex_of(n_) or {})))
            except Exception: log('margin plan',n_,traceback.format_exc()[-300:]); bad_.append((n_,traceback.format_exc()))
    # 9.9.2: every account was tried; the failed ones go back to the bar, which alerts (9.9.1: a log line only)
    return bad_
MWF=f'{HOME}/state/margin_window.json'; MWL={}; MWLK=threading.Lock()
def margin_day_lock(day,tg,key='margin',create=True):
    """9.9.5 (engine_safety.margin_window_day_lock): the short window of a decision day is fixed by that day's first plan, as the real
    core holds its target for the day (livebot._core). A same-day reprep (an on-chain source switch) changes V7's target for the same day;
    the window then moves at the next daily decision, together with the core (9.9.4 opened or closed a live short in the middle of the day).
    key: 'margin' (the margin accounts' window) or 'short:<account>' (the spot account's short advice). Kept on disk, so a restart in the
    same day keeps it too. create False: only a lock already made for that day is used (the value given is not one that belongs to it)."""
    if not day or tg is None or not ES('margin_window_day_lock'): return tg
    with MWLK:
        if not MWL.get('_loaded'):
            try:
                x_=json.load(open(MWF,encoding='utf-8'))
                if isinstance(x_,dict): MWL.update({k_:v_ for k_,v_ in x_.items() if isinstance(v_,dict)})
            except Exception: pass
            MWL['_loaded']=True
        e_=MWL.get(key)
        if isinstance(e_,dict) and e_.get('day')==day and e_.get('tg') is not None: return float(e_['tg'])
        if not create: return tg
        MWL[key]=dict(day=day,tg=float(tg))
        try: wjson(MWF,{k_:v_ for k_,v_ in MWL.items() if isinstance(v_,dict)})
        except Exception: pass
    return tg
OCH_PATH=lambda: f'{HOME}/state/core_hold.json'
OCHM={'H':None,'alert_day':None,'rel':{},'dirty':False}       # V0.11 (S0-14): the last core_hold.json read or written, kept in memory
def _och_read():
    """V0.11 (S0-14): core_hold.json as (dict, readable). A missing file is ({}, True); a file that exists and cannot be read (or is not an
    object) gives the copy kept in memory, or None when there is none, and False.
    B5 fix round: after a write that failed (OCHM dirty) the copy in memory is newer than the file, and it wins over a file that reads (or
    is missing) until a write succeeds. A file that could be read but not replaced (the Explorer preview) gave back its older target at the
    next read, and in reduced mode that older target was held: the core moved up to it (a buy) on stale data. A restart loses the copy in
    memory, as V0.10 lost the write."""
    p_=OCH_PATH(); dm_=bool(OCHM.get('dirty')) and isinstance(OCHM['H'],dict)
    if not os.path.exists(p_): return (json.loads(json.dumps(OCHM['H'])) if dm_ else {}),True
    try:
        with open(p_,encoding='utf-8') as f_: H_=json.load(f_)
    except Exception: H_=None
    if isinstance(H_,dict):
        if dm_: return json.loads(json.dumps(OCHM['H'])),True
        OCHM['H']=json.loads(json.dumps(H_)); OCHM['dirty']=False; return H_,True
    return (json.loads(json.dumps(OCHM['H'])) if isinstance(OCHM['H'],dict) else None),False
def _och_write(H_):
    """V0.11 (S0-14): kept in memory first, then written; a write that fails is logged and never raises (it no longer throws away a hold
    that was already decided). B5 fix round: it marks the copy in memory as newer than the file (dirty) until a write succeeds."""
    OCHM['H']=json.loads(json.dumps(H_))
    try: wjson(OCH_PATH(),H_); OCHM['dirty']=False; return True
    except Exception: OCHM['dirty']=True; log('onchain hold write',traceback.format_exc()[-300:]); return False
def _och_entry(a_):
    """V0.11 (B5 fix round, S0-14): one account's stored hold, checked. {} when there is none; None when it is there and not of the right
    shape (not an object, a target that is not a number from 0 to 1, a time that is not a number): a stored hold that cannot be read, not 'no
    stored target' (it raised out of oc_hold, and again in the caller's fallback, so the account got no plan at all); else the entry with
    target (and t) as numbers."""
    if a_ is None: return {}
    if not isinstance(a_,dict): return None
    try:
        x_=a_.get('target'); t_=a_.get('t')
        if isinstance(x_,bool) or isinstance(t_,bool): return None
        x_=float(x_); t_=None if t_ is None else float(t_)
        if not (0.<=x_<=1.) or (t_ is not None and not math.isfinite(t_)): return None
    except Exception: return None
    return dict(a_,target=x_,**({} if t_ is None else {'t':t_}))
def oc_hold(name,oc_,tg_,dday,now=None,kept_day=None):
    """V0.06 (engine_safety.onchain_hold): the real core's target from full on-chain data is kept per account; while the prep runs in
    reduced mode (Coin Metrics older than 3 days, a failed check, a new folder) the real core holds that last full-data target instead of
    the reduced one, for at most data.onchain_hold_days (3). Then it takes the reduced target with a loud message, so a feed that is gone
    for good does not freeze the core. From 2 days of age a message a day. Returns (target to use, hold info or None).
    V0.11 (S0-14, engine_safety.onchain_hold_failsafe): the read, the decision and the writes are apart. A write that fails (the file locked
    by an antivirus or the Explorer preview) no longer raises out of a decided hold (V0.10: the caller kept the reduced target, 0% on
    25.11 and 1.12, and the core sold everything for the day); the day's age alert is kept in memory too (one a day, also while the file is
    locked). A file that exists and cannot be read is not 'no stored target': the copy in memory is used, and with none, in reduced mode,
    the target is None (the core keeps its target and its BTC; hold.error, a money-path alert) until the core's own decision day (kept_day)
    is older than onchain_hold_days, then the reduced target is released as usual. Nothing is written over a file that could not be read.
    B5 fix round: after a write that failed, the copy in memory wins over the file until a write succeeds (_och_read), and an entry of the
    wrong shape is a hold that cannot be read (_och_entry), never an error out of the plan.
    Off = V0.10 (oc_hold_v006)."""
    if not ES('onchain_hold_failsafe',True): return oc_hold_v006(name,oc_,tg_,dday,now)
    now=time.time() if now is None else now; H_,ok_=_och_read(); H_=H_ if isinstance(H_,dict) else {}; known_=ok_ or isinstance(OCHM['H'],dict)
    a_=_och_entry(H_.get(name)); bad_=a_ is None; a_=a_ or {}      # B5 fix round: an entry of the wrong shape is a hold that cannot be read
    mode_=oc_.get('mode'); age_=oc_.get('age_days'); day_=time.strftime('%Y-%m-%d',time.gmtime(now)); hd_=float(cfgv('data','onchain_hold_days',3))
    if H_.get('_alert_day')==day_: OCHM['alert_day']=day_
    if age_ is not None and float(age_)>=2 and OCHM['alert_day']!=day_:
        OCHM['alert_day']=day_; tg(f"⚠️ נתוני ה-on-chain (Coin Metrics) בני {float(age_):.1f} ימים. הליבה האמיתית מחזיקה את היעד האחרון מנתונים מלאים (עד {cfgv('data','onchain_hold_days',3)} ימים).")
        if ok_: H_['_alert_day']=day_; _och_write(H_)
    if mode_=='full' and tg_ is not None:
        if a_.get('target')!=tg_ or a_.get('day')!=dday or bad_: H_[name]=dict(target=float(tg_),day=dday,t=round(now)); _och_write(H_)
        return tg_,None
    if a_.get('target') is not None and mode_=='reduced':
        held_d=(now-float(a_.get('t') or now))/86400.
        if held_d<=hd_:
            return float(a_['target']),dict(held=True,target=float(a_['target']),reduced_target=tg_,since=a_.get('day'),held_days=round(held_d,2),why='נתוני on-chain חסרים או ישנים: מוחזק היעד האחרון מנתונים מלאים')
        if not a_.get('released') and OCHM['rel'].get(name)!=a_.get('t'):
            OCHM['rel'][name]=a_.get('t'); a_=dict(a_,released=round(now)); H_[name]=a_
            if ok_: _och_write(H_)
            else: OCHM['H']=json.loads(json.dumps(H_)); OCHM['dirty']=True
            tg(f"⚠️ נתוני ה-on-chain חסרים יותר מ-{cfgv('data','onchain_hold_days',3)} ימים: הליבה עוברת ליעד של המצב המופחת ({(tg_ or 0)*100:.0f}%).")
        return tg_,dict(held=False,released=True,reduced_target=tg_,why='ההחזקה הסתיימה: יעד המצב המופחת')
    if mode_=='reduced' and (not known_ or bad_):
        # the stored hold cannot be read and none is kept in memory (or this account's entry is of the wrong shape): whether a full-data
        # target is held is unknown
        try: kd_=(now-pd.Timestamp(str(kept_day),tz='UTC').timestamp())/86400. if kept_day else None
        except Exception: kd_=None
        if kd_ is not None and kd_>hd_+1:
            if OCHM['rel'].get(name)!='unread:'+str(kept_day):
                OCHM['rel'][name]='unread:'+str(kept_day); tg(f"⚠️ קובץ ההחזקה של הליבה (core_hold.json) לא נקרא, ונתוני ה-on-chain חסרים: היעד של הליבה לא השתנה מאז {kept_day}, יותר מ-{hd_:g} ימים. הליבה עוברת ליעד של המצב המופחת ({(tg_ or 0)*100:.0f}%).")
            return tg_,dict(held=False,released=True,reduced_target=tg_,error=True,why='קובץ ההחזקה לא נקרא; ההחזקה הסתיימה אחרי ימי ההחזקה')
        return None,dict(held=True,target=None,reduced_target=tg_,error=True,since=kept_day,why='קובץ ההחזקה של הליבה (core_hold.json) לא נקרא'+(' (הרשומה של החשבון פגומה)' if bad_ else '')+', ונתוני ה-on-chain חסרים: הליבה שומרת את היעד שלה')
    return tg_,None
def oc_hold_v006(name,oc_,tg_,dday,now=None):
    """V0.10's on-chain hold (engine_safety.onchain_hold_failsafe off): a write that fails raises out of it."""
    now=time.time() if now is None else now; H_=rjson(OCH_PATH(),{}) or {}; a_=H_.get(name) or {}; mode_=oc_.get('mode'); age_=oc_.get('age_days')
    if age_ is not None and float(age_)>=2 and H_.get('_alert_day')!=time.strftime('%Y-%m-%d',time.gmtime(now)):
        H_['_alert_day']=time.strftime('%Y-%m-%d',time.gmtime(now)); tg(f"⚠️ נתוני ה-on-chain (Coin Metrics) בני {float(age_):.1f} ימים. הליבה האמיתית מחזיקה את היעד האחרון מנתונים מלאים (עד {cfgv('data','onchain_hold_days',3)} ימים)."); wjson(OCH_PATH(),H_)
    if mode_=='full' and tg_ is not None:
        if a_.get('target')!=tg_ or a_.get('day')!=dday: H_[name]=dict(target=float(tg_),day=dday,t=round(now)); wjson(OCH_PATH(),H_)
        return tg_,None
    if mode_=='reduced' and a_.get('target') is not None:
        held_d=(now-float(a_.get('t') or now))/86400.
        if held_d<=float(cfgv('data','onchain_hold_days',3)):
            return float(a_['target']),dict(held=True,target=float(a_['target']),reduced_target=tg_,since=a_.get('day'),held_days=round(held_d,2),why='נתוני on-chain חסרים או ישנים: מוחזק היעד האחרון מנתונים מלאים')
        if not a_.get('released'):
            a_['released']=round(now); H_[name]=a_; wjson(OCH_PATH(),H_); tg(f"⚠️ נתוני ה-on-chain חסרים יותר מ-{cfgv('data','onchain_hold_days',3)} ימים: הליבה עוברת ליעד של המצב המופחת ({(tg_ or 0)*100:.0f}%).")
        return tg_,dict(held=False,released=True,reduced_target=tg_,why='ההחזקה הסתיימה: יעד המצב המופחת')
    return tg_,None
def hold_kept(st_):
    """V0.11 (B5 fix round, S0-14): the target the real core keeps (its own, as a fraction) while its on-chain hold could not be read; None
    when it has none or it is not a number."""
    try:
        k_=(st_.get('core') or {}).get('target')
        return None if k_ is None or isinstance(k_,bool) else float(k_)
    except Exception: return None
def hold_ai_down(kept_):
    """V0.11 (B5 fix round, S0-14, under engine_safety.onchain_hold_failsafe): while the main core keeps its target because its on-chain
    hold could not be read (no V7 target this bar), the AI brain's target still goes through when it LOWERS the core (aibrain derisk_free:
    a move down at once), measured against the target the core keeps, which stands in for V7's (base). B5 skipped the brain then, so a
    de-risking target waited up to onchain_hold_days + 1 days. A target that is not lower is not applied, and it leaves no trace in the
    brain's clamp record: the record gets the target the core keeps (the one in force), so a later rise is limited from there."""
    h0_=json.loads(json.dumps(AIB.st.get('rt_hist') or []))
    r_=AIB.real_target(base=kept_)
    if r_ and r_.get('target') is not None and float(r_['target'])<float(kept_)-1e-9: return dict(r_,hold_down=True)
    if r_:
        AIB.st['rt_hist']=h0_; AIB._rt_note(AIB.clock(),kept_)
        AIB.st['rt_why']='קובץ ההחזקה של הליבה לא נקרא: הליבה שומרת את היעד שלה, ויעד המוח חל רק אם הוא נמוך ממנו'
    return None
def hold_champion_down(kept_):
    """V0.11 (B5 fix round, S0-14): the same for the champion the user's authority follows: its target, computed against the target the core
    keeps (in place of V7's), goes through only when it is lower; otherwise the champion's record (base, applied) is left as it was."""
    C_=AUTH.A.get('champion'); c0_=json.loads(json.dumps(C_)) if isinstance(C_,dict) else None
    r_=AUTH.champion_target(kept_,loop_exposure); C2_=AUTH.A.get('champion')
    low_=bool(r_ and r_.get('target') is not None and float(r_['target'])<float(kept_)-1e-9)
    if not low_ and c0_ is not None and isinstance(C2_,dict): C2_.clear(); C2_.update(c0_)
    if isinstance(C2_,dict):
        if C2_.get('v7') is not None: C2_['v7']=None
        AUTH._off_row(C2_)          # V0.11 last checks (S2E-E6): V7's target is not known in this bar: the row says so, and a yes to the end of its lead waits 24 hours
    return dict(r_,hold_down=True,v7=None,kept=round(float(kept_),4)) if low_ else None
# ---- V0.11 stage 2, batch S2C (M9, enforce.envelope): the parts that learn propose, V7ns decides (envelope.py)
ENVM={'S':None}
def env_state():
    """state/envelope.json (one record per account: the last bar's target, the gap of a step up, each route's moves of the day). Memory first: a file
    that cannot be read is no reason to forget a gap the process knows; at a start without it the core's own target in its books stands in"""
    if ENVM['S'] is None: d_=rjson(f'{HOME}/state/envelope.json',None); ENVM['S']=d_ if isinstance(d_,dict) else {}
    return ENVM['S']
def env_approvals(acct):
    """the owner's approvals in force for an account: the approval records (T4) and T3's renewal list until its deadline"""
    return ENVL.approvals_of([r_ for r_ in ALG.approvals(HOME,5000) if r_.get('kind')=='route_approve'],rjson(f'{HOME}/state/renewals.json',{}) or {},time.time(),acct)
def env_manifest():
    """(True / False / None, hash): the running code and settings are the approved ones (T4's manifest); None: the audit is off, not known"""
    if not ALG.on(conf.get('enforce')) or EN('manifest_guard')=='off': return None,None
    M_=ALG.m_load(HOME)
    if not M_.get('approved'): return None,None
    return not M_.get('pending'),(M_['approved'] or {}).get('all')
def env_active(LVB):
    """the sleeves of an account that trade real money now by a route that is not V7ns (renewal_routes' own rules)"""
    st_=LVB.st or {}; out_=[]
    if (st_.get('harvest') or {}).get('mode')=='real': out_.append('harvest')
    sw_=LVB.swing_state() if hasattr(LVB,'swing_state') else dict(real=bool((st_.get('swing_ok') or {}).get('on')))
    if sw_.get('real'): out_.append('swing')
    if LVB.cfg.get('lab_rules'): out_.append('lab')
    if st_.get('core_mode')=='experiment' and (st_.get('experiment') or {}).get('state')=='on': out_.append('experiment')
    return out_
def env_demoted(LVB):
    """(harmed, spent): the routes the owner demoted on a harm alarm's proposal (T5: no demotion is automatic, O24) and the ones whose loss budget is
    spent (T1; a budget exists only after the owner set one)"""
    H_=((LVB.st or {}).get('harm') or {}).get('demoted') or {}; C_=((LVB.st or {}).get('ctl') or {}).get('sl') or {}
    return {str(k_) for k_ in H_},{ENVL.SLEEVE_ROUTE[k_] for k_,v_ in C_.items() if k_ in ENVL.SLEEVE_ROUTE and isinstance(v_,dict) and v_.get('spent')}
def env_props(rt_,ch_,on_):
    """the core's override of this bar as a proposal, with the age of what it was made from (stage 1 lets one route move the core at a time). S2E second fix round (S2E-R1): a lead that ended or is
    held proposes nothing: it is a constraint that only lowers (lead_cap)"""
    if (rt_ or {}).get('ended') or (not rt_ and (ch_ or {}).get('held')): return []
    if rt_:
        A_=dict(AB.AUTH_SAFE,**((AIB.st.get('cfg') or {}).get('auth_safety') or {})); d_=(AIB.st.get('decisions') or [{}])[-1]
        return [dict(route='ai_authority',target=rt_.get('target'),as_of=d_.get('t'),max_age_s=float(A_.get('max_age_h') or 48)*3600)]
    if ch_:
        try: t_=float(pd.Timestamp(LOOP.exposure_series(ch_.get('family')).index[-1]).timestamp())+86400.
        except Exception: t_=None
        return [dict(route='champion',target=ch_.get('target'),as_of=t_,max_age_s=2*86400.)]
    if on_: return [dict(route='one_real',target=on_.get('target'),as_of=CNB.get('t'),max_age_s=1800.)]
    return []
def lead_cap(rt_,ch_):
    """S2E second fix round (S2E-R1): the constraint of a lead that ended, or that the freeze holds: the envelope's floor target is never above it. Reduce-only: it needs no approval and gets no
    older, so the envelope does not lift the core from it to V7 by refusing the route"""
    x_=rt_ if (rt_ or {}).get('ended') else ch_ if not rt_ and (ch_ or {}).get('held') else None
    return {'lead_end':x_['target']} if x_ and x_.get('target') is not None else {}
def env_plan(LVB,twin,tg_,dday,props_,parts_,px,hold_=None,exp_=None,cap_=None):
    """plan['envelope'] of one account and bar, after wait_oc, oc_hold and every override of the core. 'shadow' (the default) records what the
    envelope decides and changes nothing; 'on' (the owner's click) puts its target into the plan. A route the owner demoted (T5) falls back in either.
    With no override the core's target and its decision id are stage 1's, bit for bit, in every mode. exp_ (V0.11 S2C fix round): the experiment's proposal of an
    account whose core runs one (exp_plan; envelope.budgeted): in 'on' (or when the owner demoted it) a refused one gets V7ns' target of the day. Never raises."""
    mode_=EN('envelope')
    if mode_=='off': return None
    now_=time.time(); e_=None
    try:
        S_=env_state().setdefault(LVB.name,{}); st_=LVB.st or {}; eq_=(LVB.status or {}).get('equity') or LVB.capital(); lot_=ENVL.lot_frac(px,eq_)
        A_=env_approvals(LVB.name); mok_,mh_=env_manifest(); harm_,spent_=env_demoted(LVB); day_=time.strftime('%Y-%m-%d',time.gmtime(now_))
        bad_=[k_ for k_ in ('dq','risk','state') if (parts_ or {}).get(k_) not in (None,'ok','off','shadow')]
        for p_ in props_:
            p_['ok']=not bad_
        turned_={p_['route']:ENVL.turned(S_,p_['route'],p_.get('target'),day_) for p_ in props_}
        dem_=any(p_['route'] in harm_ for p_ in props_); on_now_=mode_=='on' or dem_
        prev_=S_.get('env') if (S_.get('mode')=='on')==on_now_ else S_.get('real')
        if prev_ is None and on_now_ and (st_.get('core') or {}).get('target') is not None: prev_=dict(T=float(st_['core']['target']),F=tg_,route=props_[0]['route'] if props_ else None)
        cx_=dict(now=now_,lot=lot_,constraints=dict(cap_ or {}),hard_max=1.,manifest_ok=mok_,harmed=harm_,spent=spent_,turned=turned_,turn_max=POL.param('envelope.turn_max',conf),prev=prev_,
                 step_ok=(A_.get('envelope_step') or {}).get('state')=='ok')
        try: e_=ENVL.evaluate(tg_,props_,A_,cx_)
        except Exception as x_:
            f_=ENVL.floor_target(tg_,cap_); log('envelope',LVB.name,traceback.format_exc()[-300:]); e_=dict(target=f_,F=f_,v7=tg_,accepted=[],codes=[('envelope','error:'+type(x_).__name__)],gap=0.,state=dict(t=now_,T=f_,F=f_,route=None))
        sl_=ENVL.sleeves(env_active(LVB),A_,cx_); xd_=env_exp(LVB,exp_,A_,cx_,not bad_,eq_,mode_,tg_,dday,sl_); sent_=twin.get('core_target') if twin is not None else None
        out_=dict(v=1,mode=mode_,t=round(now_),target=e_['target'],F=e_['F'],v7=e_['v7'],accepted=e_['accepted'],codes=[list(c_) for c_ in e_['codes']],why=ENVL.why_he(e_['codes']),gap=round(float(e_['gap'] or 0.),6),
                  proposals=[dict(route=p_['route'],target=p_.get('target'),as_of=p_.get('as_of')) for p_ in props_],manifest=mh_,manifest_ok=mok_,lot=lot_,sleeves=sl_,
                  approvals={k_:dict(v_) for k_,v_ in A_.items()},hold=(hold_ or {}).get('why') if isinstance(hold_,dict) else None,later=dict(cons_scale=(twin or {}).get('cons_scale')),applied=bool(on_now_ and twin is not None))
        if xd_ is not None:
            out_['experiment']=xd_
            if xd_['why']: out_['codes'].append(['experiment',xd_['why']]); out_.update(why=ENVL.why_he(out_['codes']),applied=bool(out_['applied'] or xd_['applied']))
        if twin is not None:
            base_=twin.get('decision_day') if (not on_now_ or e_['accepted'] or cap_) else dday
            key_=[e_['accepted'],round(float(e_['gap'] or 0.),6)] if on_now_ else [[p_['route'] for p_ in props_[:1]],0.]
            E_=S_.get('eff') or {}
            n_=int(E_.get('n') or 0) if E_.get('day')==base_ else 0
            if E_.get('day')==base_ and E_.get('key') not in (None,key_) and on_now_: n_+=1          # the envelope's own act inside a decision day (an approval that ended, a step): a new decision id, so the core follows within one bar
            S_['eff']=dict(day=base_,key=key_,n=n_)
            if on_now_:
                twin.update(core_target=e_['target'],decision_day=f'{base_}~e{n_}' if n_ and base_ is not None else base_)
                if not e_['accepted'] and props_:          # the override did not go through: the plan says so, and its fields no longer claim the core
                    for k_ in ('ai','champion','one'):
                        if k_ in twin: twin[k_+'_refused']=twin.pop(k_)
            S_['real']=dict(T=twin.get('core_target'),F=e_['F'],route=(e_['accepted'] or [None])[0] if on_now_ else (props_[0]['route'] if props_ else None),t=now_,**({k_:e_['state'].get(k_) for k_ in ('gap0','gap_t','gap_route')} if on_now_ else {}))
        S_['env']=e_['state']; S_['mode']='on' if on_now_ else 'shadow'
        if [out_['codes'],{k_:v_['ok'] for k_,v_ in sl_.items()},out_['applied']]!=S_.get('told'):
            S_['told']=[out_['codes'],{k_:v_['ok'] for k_,v_ in sl_.items()},out_['applied']]
            if out_['codes'] or any(not v_['ok'] for v_ in sl_.values()):
                log('envelope',LVB.name,mode_,out_['why'],{k_:v_['why'] for k_,v_ in sl_.items() if not v_['ok']})
                if ALG.on(conf.get('enforce')): ALG.append(HOME,'envelope',dict(acct=LVB.name,mode=mode_,applied=out_['applied'],target=out_['target'],sent=sent_,F=out_['F'],codes=out_['codes'],sleeves={k_:v_['why'] for k_,v_ in sl_.items() if not v_['ok']}))
            if out_['applied'] and out_['codes']: tg(f"🛡️ המעטפת ({LVB.name}): {out_['why']}. יעד הליבה {float(out_['target'] or 0)*100:.0f}% (V7: {float(tg_ or 0)*100:.0f}%).")      # what it did to the real target is said once
        try: wjson(f'{HOME}/state/envelope.json',env_state(),default=str)
        except Exception as x_: log('envelope','state not saved',repr(x_)[:120])
        return out_
    except Exception:
        log('envelope',LVB.name,traceback.format_exc()[-400:])
        # doubt: V7ns after its holds. In 'on' the plan falls back to it; in shadow the plan is untouched and the error is on record
        if mode_=='on' and twin is not None and twin.get('core_target')!=ENVL.floor_target(tg_,cap_): twin.update(core_target=ENVL.floor_target(tg_,cap_),decision_day=(str(dday)+'~err') if dday is not None else dday)
        if mode_=='on' and exp_ and not exp_.get('refused'): exp_.update(asked=exp_.get('target'),target=tg_,refused='error',day=(str(dday)+'~x') if dday is not None else dday)
        return dict(v=1,mode=mode_,t=round(now_),target=tg_,F=tg_,v7=tg_,accepted=[],codes=[['envelope','error']],why=ENVL.WHY_HE['error'],gap=0.,sleeves={},error=True,applied=mode_=='on')
def exp_plan(LVB,pr,dday):
    """the experiment of an account whose core runs one: its own rule's target today, with the close it was made from; None with none on. A rule that fails (V0.11 S2C
    second fix round): with the envelope off None, as before; else a proposal with no target and the error's name, so the envelope answers it (env_exp)"""
    st_=LVB.st or {}
    if st_.get('core_mode')!='experiment' or (st_.get('experiment') or {}).get('state')!='on': return None
    try:
        dd2=pr['d'].close; ok2=(dd2.index+pd.Timedelta(days=1))<=pd.Timestamp.now(tz='UTC'); xid=st_['experiment']['id']; C_=dd2[ok2].astype(float)
        ex_=dict(id=xid,target=fac().experiment_target(xid,C_),day=dday)
        if EN('envelope')!='off': ex_['as_of']=round(float(C_.index[-1].timestamp())+86400.) if len(C_) else None
        return ex_
    except Exception as x_:
        log('experiment plan',traceback.format_exc()[-300:])
        return dict(id=(st_.get('experiment') or {}).get('id'),target=None,day=dday,error=type(x_).__name__) if EN('envelope')!='off' else None
def env_exp(LVB,exp_,A_,cx_,fresh_,eq_,mode_,tg_,dday,sl_):
    """V0.11 S2C fix round (M9: 'any experimental controller output passes the envelope'): the experiment's proposal through envelope.budgeted. Refused in 'on', or
    demoted by the owner in either mode: the plan's experiment gets V7ns' target of the day and a decision id of its own, so the core follows at its next step
    (on the experiment's dollars: _experiment_target). Shadow records. The gate's check 15 reads the same answer (sleeves). A rule that failed (exp_plan's error)
    is an input that is missing: refused with its own code (rule_error), after what the approval itself says (revoked, expired, demoted: the same as with a target)."""
    X_=(LVB.st or {}).get('experiment') or {}
    if not exp_ or exp_.get('id')!=X_.get('id'): return None
    bud_=float(X_.get('budget_usd') or 0.); ok_,why_=ENVL.budgeted(dict(route='experiment',idea=exp_.get('id'),target=exp_.get('target'),as_of=exp_.get('as_of'),max_age_s=2*86400.,ok=fresh_,budget_usd=min(float(eq_ or bud_),bud_),lost_usd=X_.get('lost_usd'),error=exp_.get('error')),A_,cx_)
    act_=not ok_ and (mode_=='on' or 'experiment' in (cx_.get('harmed') or ()))
    if 'experiment' in sl_: sl_['experiment'].update(ok=ok_,why=why_)
    d_=dict(id=exp_.get('id'),asked=exp_.get('target'),ok=ok_,why=why_,budget_usd=bud_,target=tg_ if act_ else exp_.get('target'),applied=act_,**({'error':exp_['error']} if exp_.get('error') else {}))
    if act_: exp_.update(asked=exp_.get('target'),target=tg_,refused=why_,day=f'{dday}~x' if dday is not None else dday)
    return d_
def route_limits(route,acct):
    """the numbers an approval of a route given now would carry: a route of the core its deviation in lots and its moves a day; an experiment its idea, its budget in dollars
    and its loss cap; a sleeve has its own budget and limits elsewhere (delta_lots stays on its record, as the first build wrote it)"""
    if route=='experiment':
        b_=ACCTS.get(acct); X_=((b_.st if b_ is not None else None) or {}).get('experiment') or {}
        return dict(idea=str(X_.get('id')),budget_usd=float(X_.get('budget_usd') or 0.),loss_cap_pct=float(X_.get('loss_cap_pct') or 0.)) if X_.get('state')=='on' else None
    return dict(delta_lots=float(POL.param('envelope.delta_lots',conf)),**({'turn_max':float(POL.param('envelope.turn_max',conf))} if (ENVL.ROUTES.get(route) or {}).get('where')=='core' else {}))
def route_more(route,acct,A_=None,lim_=None):
    """V0.11 S2C fix round: the numbers in which an approval given now goes beyond the one in force ([] = none, or none is in force): it waits like a new one"""
    a_=(env_approvals(acct) if A_ is None else A_).get(route) or {}; l_=route_limits(route,acct) if lim_ is None else lim_
    if a_.get('state')!='ok' or not l_ or (route!='experiment' and (ENVL.ROUTES.get(route) or {}).get('where')!='core'): return []
    if route=='experiment' and a_.get('idea') is not None and a_.get('idea')!=l_.get('idea'): return []          # another experiment: not a renewal
    return ENVL.larger(l_,a_)
def route_he(route,L_):
    """an approval's numbers in words"""
    L_=L_ or {}; n_=lambda x_: f'{float(x_):g}'
    if route=='experiment': return ' ו'.join([x_ for x_ in (f"תקציב {n_(L_['budget_usd'])}$" if L_.get('budget_usd') is not None else '',f"תקרת הפסד {n_(L_['loss_cap_pct'])}%" if L_.get('loss_cap_pct') is not None else '') if x_]) or 'בלי מספרים משלו'
    if (ENVL.ROUTES.get(route) or {}).get('where')!='core': return ''
    return 'סטייה של עד '+(f"{n_(L_['delta_lots'])} מנות מינימום מ-V7ns" if L_.get('delta_lots') is not None else 'מה שאישרת אז')+(f", והזזה של עד {float(L_['turn_max'])*100:g}% מהחשבון ביום" if L_.get('turn_max') is not None else '')
def route_wait(route,acct):
    """the waiting request of a route's approval (state/governance.json), or None"""
    return (_gov_load().get('pending') or {}).get(f'route:{route}:{acct}')
def route_wait_he(route,p_):
    """a waiting request's own numbers in words: they are what comes into force when its time comes"""
    L_=((p_ or {}).get('args') or {}).get('limits'); return route_he(route,L_) if L_ else ''
def route_over(route,L_):
    """V0.11 S2C second fix round (engine_safety.route_last_word): what a new request with these numbers is to the one that waits (gov_request's over): 'same' (nothing
    new: it goes on waiting), 'clock' (the same idea and no number larger: these numbers replace its own, and its start time stays) or 'new' (a number is larger, or it is
    of another experiment: it is replaced, and the new one waits 24 hours of its own)"""
    def f_(p_):
        W_=((p_ or {}).get('args') or {}).get('limits') or {}
        if not L_ or (route!='experiment' and (ENVL.ROUTES.get(route) or {}).get('where')!='core') or W_==L_: return 'same'
        return 'new' if not W_ or str(W_.get('idea'))!=str(L_.get('idea')) or ENVL.larger(L_,W_) else 'clock'
    return f_
def gov_route(kind):
    """the route of the core whose approval a governance request of another kind carries with it when it comes due (route_gov_approval), or None"""
    k_=str(kind or ''); return k_ if k_ in ('ai_authority','one_real') else 'champion' if k_.startswith('authority:champion') or (k_=='authority:follow' and ES('route_last_word',True)) else None          # ('follow' is the name the authority's proposal of the champion has: until FINB its approval left no record of the route)
def gov_route_limits(route,p_):
    """V0.11 FINB (S2C-B2, engine_safety.route_last_word): the numbers of the route's approval that a due request of another kind brings into force: the ones it was asked
    with (args.route_limits), never the parameters of the moment it comes due. An approval of the route given after that asking was his later word: no number of the
    request goes beyond it, and one he ended after it stays ended (False). A request written before this rule holds no numbers: the smaller of the ones in force and the
    parameter's. None (no time of asking: applied by the click itself; the switch off): route_approval reads the parameters now"""
    if not ES('route_last_word',True) or not p_.get('asked'): return None
    L_=(p_.get('args') or {}).get('route_limits'); a_=env_approvals('main').get(route) or {}; later_=float(a_.get('t') or 0)>float(p_.get('asked') or 0)
    if later_ and a_.get('state')=='revoked': return False
    if L_ and not later_: return dict(L_)
    return {k_:(min(float(v_),float(a_[k_])) if a_.get(k_) is not None else v_) for k_,v_ in (L_ or route_limits(route,'main')).items()}
def auth_route_he(kind):
    """V0.11 FINB (S2C-B2, engine_safety.route_last_word): the numbers, in words, of the route's approval that a yes to this proposal of the authority brings into force ('' = none)"""
    rt_=gov_route('ai_authority' if kind=='ai' else 'authority:'+str(kind)) if ES('route_last_word',True) else None; return route_he(rt_,route_limits(rt_,'main')) if rt_ else ''
def route_drop(route,acct,why,since=None):
    """what the owner did last counts (engine_safety.route_last_word): an approval of a route that is in force now ends the request of the same route that still
    waits, or the older numbers would replace it a day later. since: the time this approval was asked for (a request made after it stays). The dropped one in words, or None"""
    if not ES('route_last_word',True): return None
    p_=route_wait(route,acct)
    if not p_ or (since is not None and float(p_.get('asked') or 0)>float(since)): return None
    gov_cancel(f'route:{route}:{acct}',why); return f"{route_wait_he(route,p_) or p_.get('he')} (הייתה נכנסת לתוקף ב-{p_.get('at_s')} UTC)"
def route_say(route,acct,A_):
    """the confirm text of the page's approve button: the number that will be in force, the one in force now when it changes, and when: at once, after the wait, or at
    the time of the request that already waits (V0.11 S2C second fix round: route_over), and what happens to that one"""
    he_=(ENVL.ROUTES.get(route) or {}).get('he') or route; L_=route_limits(route,acct); a_=A_.get(route) or {}; d_=float(POL.param('envelope.approval_days',conf))
    if L_ is None: return f'{he_}: אין ניסוי פעיל בחשבון הזה, ולכן אין מה לאשר (האישור ניתן בלחיצה שמתחילה ניסוי).'
    dm_=route in ((((getattr(ACCTS.get(acct),'st',None) or {}).get('harm') or {}).get('demoted')) or {}); ok_=a_.get('state')=='ok'; more_=route_more(route,acct,A_,L_)
    now_he=route_he(route,L_); was_=route_he(route,a_) if ok_ else ''
    w_=not (ok_ and not dm_ and not more_) and gov_delay_on(); p_=route_wait(route,acct) if ES('route_last_word',True) else None; hw_=route_over(route,L_)(p_) if p_ and w_ and ES('gov_keep_clock',True) else 'new'
    was_w=f"{route_wait_he(route,p_)}{', ' if route_wait_he(route,p_) else ''}נכנסת לתוקף ב-{p_.get('at_s')} UTC" if p_ else ''
    if p_ and w_ and hw_!='new':
        return f"{he_}: לאשר ל-{d_:g} ימים?"+(f' ייכנס לתוקף: {now_he}.' if now_he else '')+(f' עכשיו בתוקף: {was_}.' if was_ and was_!=now_he else '')+(' הבקשה הזו כבר ממתינה, ולחיצה נוספת לא מתחילה את השעון מחדש:' if hw_=='same' else f' המספרים האלה מחליפים את הבקשה שממתינה ({route_wait_he(route,p_)}), והשעון שלה נשמר כי אף מספר לא גדול יותר:')+f" נכנס לתוקף ב-{p_.get('at_s')} UTC."
    if p_: was_w=f' הבקשה שממתינה ({was_w}) '+('תבוטל.' if not w_ else 'תוחלף בזו.')
    return f"{he_}: "+('לחדש' if ok_ and not dm_ and not more_ else 'לאשר')+f" ל-{d_:g} ימים?"+(f' בתוקף אחרי האישור: {now_he}.' if now_he else '')+(f' עכשיו בתוקף: {was_}.' if was_ and was_!=now_he else '')+\
        ((' המספר גדול ממה שבתוקף, ולכן זה אישור חדש:' if more_ else ' המסלול הורד או שאין לו אישור בתוקף:')+f" נכנס לתוקף אחרי {float(cfgv('governance','delay_h',24)):g} שעות." if w_ else ' נכנס לתוקף מיד.')+was_w
def route_approval(route,acct,via,revoke=False,limits=None,since=None):
    """the owner's approval of one real-money route (a T4 record: kind route_approve): its limits (route_limits, or the ones the owner saw when he asked: a request that waited),
    its expiry (envelope.approval_days) and the manifest it was given on; revoke: the record that ends it. Written only on the owner's click or on
    a governance request the owner made (gov_tick), never by the authority. It ends the route's request that still waits (route_drop; since: when a request of another
    kind that this approval comes from was made)"""
    now_=time.time(); mh_=env_manifest()[1]
    L_=None if revoke else (dict(limits) if limits else {} if route=='envelope_step' else route_limits(route,acct))
    if L_ is None and not revoke: return dict(ok=False,error='אין ניסוי פעיל בחשבון הזה: האישור ניתן בלחיצה שמתחילה ניסוי')
    lim_=dict(acct=acct,revoke=True) if revoke else dict(acct=acct,state='live-small',**L_)
    dd_=1. if route=='envelope_step' else float(POL.param('envelope.approval_days',conf))
    r_=ALG.record_approval(HOME,'route_approve',route=route,limits=lim_,manifest=mh_,expires=None if revoke else round(now_+dd_*86400),by='user',via=via,acct=acct)
    if r_.get('ok'): log('route approval',route,acct,'revoked' if revoke else 'until',r_.get('expires'),via)
    if r_.get('ok') and not revoke:
        # T5: a new approval of a route the owner had demoted ends the demotion (its own 24 hours have passed: env_route_set, gov_tick)
        b_=ACCTS.get(acct); D_=((b_.st.get('harm') or {}).get('demoted') or {}) if b_ is not None else {}
        if route in D_:
            with b_.lock: D_.pop(route,None); b_._ctl_op(op='demote_end',route=route)
    if r_.get('ok') and not str(via).startswith('governance:route:'):
        d_=route_drop(route,acct,'האישור בוטל' if revoke else 'אישור מאוחר יותר של אותו מסלול נכנס לתוקף במקומה',since=since)
        if d_ and not revoke: r_=dict(r_,dropped=d_)
    return r_
def route_gov_approval(k_,p_):
    """a governance request of the owner that came due and was applied turns on a real-money route: its approval record goes with it (gov_tick)"""
    s0_=p_.get('asked')          # V0.11 S2C second fix round: a route's request made after this one was asked goes on waiting (route_drop)
    try:
        if k_.startswith('harvest_real:'): return route_approval('harvest_real',k_.split(':',1)[1],'governance:'+k_,since=s0_)
        if k_.startswith('module:'):          # V0.11 stage 2 (S2E): a module back in real money: his request is its route's approval
            _,s_,n_=k_.split(':',2); rt_={'swing':'swing','lab':'lab_rule'}.get(s_); return route_approval(rt_,n_,'governance:'+k_,since=s0_) if rt_ else None
        if k_.startswith('loop:') or (k_.startswith('raise:') and (p_.get('args') or {}).get('mode')=='real'): return route_approval('harvest_real',str((p_.get('args') or {}).get('acct') or 'main'),'governance:'+k_,since=s0_)
        if gov_route(k_):
            l_=gov_route_limits(gov_route(k_),p_); return route_approval(gov_route(k_),'main','governance:'+k_,limits=l_,since=s0_) if l_ is not False else None
    except Exception as e_: log('route approval',k_,repr(e_)[:160])
    return None
def route_ask(route,acct,why=''):
    """the governance request of a route's approval (24 hours), with the numbers the owner is shown now: they are what comes into force. A route has one waiting
    request, and the owner's last one counts (V0.11 S2C second fix round, engine_safety.route_last_word: route_over); the answer carries its numbers and its time"""
    he_=(ENVL.ROUTES.get(route) or {}).get('he') or 'עלייה חזרה ליעד של V7 בבת אחת'; L_=None if route=='envelope_step' else route_limits(route,acct); t_=route_he(route,L_)
    if route=='experiment' and L_ is None: return dict(ok=False,error='אין ניסוי פעיל בחשבון הזה: האישור ניתן בלחיצה שמתחילה ניסוי')
    lw_=bool(ES('route_last_word',True))
    r_=gov_request('route:'+route+':'+acct,f'אישור מסלול: {he_}'+(f' ({acct})' if acct!='main' else '')+(f', {t_}' if t_ else ''),dict(route=route,acct=acct,**({'limits':L_} if L_ else {})),over=route_over(route,L_) if lw_ else None)
    return dict(r_,limits_he=route_wait_he(route,route_wait(route,acct))) if lw_ and r_.get('pending') else r_          # (read back from the request itself)
def route_click_approval(route,acct):
    """the same for a route turned on at once by the owner's click (the swing, the lab's rules, an experiment). V0.11 S2C fix round: a route the owner revoked or
    demoted, or a larger number for one in force, is a new approval on every button: it waits its 24 hours here too (the first build ended the hold at once)"""
    try:
        A_=env_approvals(acct); dm_=route in ((((getattr(ACCTS.get(acct),'st',None) or {}).get('harm') or {}).get('demoted')) or {})
        why_='המסלול הורד אחרי הצעה של שומר הנזק' if dm_ else 'האישור של המסלול בוטל' if (A_.get(route) or {}).get('state')=='revoked' else 'המספרים גדולים מאלה שבתוקף' if route_more(route,acct,A_) else None
        if why_ and gov_delay_on(): return dict(route_ask(route,acct),wait_why=why_,route=route,demoted=bool(dm_))
        return route_approval(route,acct,'click')
    except Exception as e_: log('route approval',route,repr(e_)[:160]); return None
def route_note(r_,g_):
    """the click's answer to the page when the route's approval waits: what waits, why and until when (the click itself was done)"""
    if not isinstance(r_,dict) or not isinstance(g_,dict) or not (g_.get('pending') or g_.get('ok') is False): return r_
    on_=EN('envelope')=='on' and EN('gate')=='on' and EN('gate.envelope')=='on'; x_=g_.get('route')=='experiment'
    t_=(g_.get('wait_why') or 'האישור של המסלול בוטל')+(f", ולכן האישור שלו ממתין {'' if g_.get('already') or g_.get('clock_kept') else f"{float(cfgv('governance','delay_h',24)):g} שעות: "}עד {g_.get('at')} UTC{', '+g_['limits_he'] if g_.get('limits_he') else ''}. "+(f"הבקשה הקודמת הוחלפה: {g_['dropped']}. " if g_.get('dropped') else '') if g_.get('pending') else f", והאישור החדש לא נרשם: {g_.get('error') or 'שגיאה'}. ")+\
       ('עד אז הליבה של החשבון הולכת לפי היעד של V7, בתוך התקציב של הניסוי.' if x_ and (EN('envelope')=='on' or g_.get('demoted')) else 'עד אז הניסוי רץ, והחריגה נרשמת (המעטפת עוד לא אוכפת).' if x_ else
        'עד אז המסלול לא קונה.' if on_ else 'עד אז קניות של המסלול נרשמות כחריגה (כדי לעצור אותן צריך שהשער, הבדיקה שלו למעטפת והמעטפת יהיו כולם במצב on).')
    r_['note']=((r_.get('note') or '')+' '+t_).strip(); r_['route_wait']=dict(at=g_.get('at'),why=g_.get('wait_why'),already=bool(g_.get('already')),kind=g_.get('kind')); return r_
def route_clicked(bot,a_,b,r_,rules0=()):
    """POST /api/live/<action>: what the owner's click turned on at once in real money is approved by that click (the swing, a rule of the lab that was not
    on before, an experiment, the harvest when the governance delay is off). A refused or a waiting request approves nothing. A route that was revoked or
    demoted waits its 24 hours (route_click_approval), and the answer to the page says so (route_note)."""
    if not (r_ or {}).get('ok') or (r_ or {}).get('pending'): return None
    if a_=='swing' and bool(b.get('on')): return route_click_approval('swing',bot.name)
    if a_=='experiment': return route_click_approval('experiment',bot.name)
    if a_=='risk' and b.get('lab_rules') and set(bot.cfg.get('lab_rules') or [])-set(rules0 or ()): return route_click_approval('lab_rule',bot.name)
    if a_=='harvest' and b.get('mode')=='real' and ((bot.st.get('harvest') or {}).get('mode'))=='real': return route_click_approval('harvest_real',bot.name)
    return None
# ---- V0.11 last checks (S2E-E1, engine_safety.route_last_word): the owner's last word on what waits, in one table. WAITS: what every kind of waiting request (state/governance.json; its name up to the
# first ':') raises or sets, and in which account (None: in all). WORDS: every act of the owner that lowers, ends or sets something, from any page or the API, what it is about ('*': everything that trades in
# the account) and how the request it ends says so. An act ends each request that shares a subject with it (last_word); a request that comes due asks the audit journal and the state once more
# (later_word). A new kind of request with no line here fails tests/test_v011_fine.py
ROUTE_SUBJ=dict(ai_authority='ai',champion='champion',one_real='one',experiment='experiment',harvest_real='harvest',swing='swing',lab_rule='lab',envelope_step='step')
AUTH_SUBJ=dict(follow=('champion','core'),follow_step=('champion','core'),follow_off=('champion_end','core'),cons_on=('mode','core'),cons_off=('mode','core'),experiment=('experiment','core'),gates_on=('gates',),gates_off=('gates',),
               hv_variant=('gate',),hv_variant_off=('gate',),lesson=('lesson',),release_cash=('hold','core'))
WAITS={
    'harvest_real':lambda x,a:({'harvest'},x[1]),
    'raise':lambda x,a:({'harvest','ladder'},x[1]),                                  # a step of the loop's ladder
    'loop':lambda x,a:({'harvest','loop'},str(a.get('acct') or 'main')),              # a promotion of the loop
    'module':lambda x,a:({x[1]},x[2]),
    'sleeve':lambda x,a:({x[1]},x[2]),
    'hv_release':lambda x,a:({'hold','core'},x[1]),                                  # the harvest's money to the core
    'route':lambda x,a:({ROUTE_SUBJ[x[1]]}|({'core'} if x[1] in ('ai_authority','champion','one_real','envelope_step') else set()),x[2]),
    'ai_authority':lambda x,a:({'ai','core'},'main'),
    'ai_off':lambda x,a:({'ai_end','core'},'main'),
    'authority':lambda x,a:(set(AUTH_SUBJ[x[1]]),str(a.get('acct') or 'main')),
    'one_real':lambda x,a:({'one','core'},'main'),
    'exec_wait':lambda x,a:({'exec_wait'},'main'),
    'glide':lambda x,a:({'glide'},None),
    'safety':lambda x,a:_set_subj({'live':'live.safety.','engine':'engine_safety.','enforce':'enforce.'}[x[1]]+x[3],x[2]),
    'rules':lambda x,a:_set_subj(x[2],x[1]),
    'risk':lambda x,a:({'set:live.'+str(k_) for k_ in a.get('values') or {}},x[1]),
    'loss_stop':lambda x,a:_set_subj('live.safety.loss_stop',x[1]),
}
WORDS=dict(
    harvest_off=(('harvest',),'כיבית את הקציר'), harvest_shadow=(('harvest',),'העברת את הקציר לצל'), harvest_paused=(('harvest',),'השהית את הקציר'),
    harvest_less=(('harvest',),'הקטנת את התקציב או את הגבולות של הקציר'), harvest_sell_all=(('harvest',),'ביקשת למכור את כל המנות של הקציר'),
    core_mode=(('mode','experiment'),'קבעת בעצמך את מצב הליבה'), swing_off=(('swing',),'כיבית את התנודה הקצרה'), lab_less=(('lab',),'הסרת כלל של המעבדה מהכסף האמיתי'),
    ai_off=(('ai','ai_end'),'כיבית את הסמכות של מוח ה-AI'), authority_off=(('champion',),'הסמכות כובתה'), authority_less=((),'אישרת פעולה שמורידה את אותו דבר'),
    one_off=(('one',),'ביטלת את האישור של ההחלטה האחת'), account_off=(('*',),'כיבית את הכסף האמיתי בחשבון'), halt=(('*',),'עצרת את המסחר בחשבון'), stop=(('*',),''),
    envelope_off=(('loop','ladder'),'כיבית את המעטפת של הלולאה'), envelope_less=(('loop','ladder'),'הקטנת את המעטפת של הלולאה'), ladder_off=(('ladder',),'הורדת את הסולם של הלולאה'),
    loop_reject=(('loop',),'דחית את ההצעה'), lesson_off=(('lesson',),'כיבית את הלקח'), lessons_shadow=(('lesson',),'העברת את הלקחים לצל'),
    setting=((),'שינית בעצמך את אותה הגדרה'), loss_stop_on=(('set:live.safety.loss_stop',),'הפעלת את עצירת ההפסד'))
MODE_OF={'authority:cons_on':'conservative','authority:cons_off':'v7','authority:experiment':'experiment'}          # the core mode a request sets (a route's approval of an experiment: the experiment's)
def _set_subj(key,n_): return {'set:'+str(key)},(n_ if str(key).startswith('live.') else None)
def wait_on(kind,p_=None):
    """(what a waiting request raises or sets, its account or None), by WAITS. One that has no line there, or has the wrong shape, is about '?': only an act on the whole account ends it"""
    a_=p_.get('args') if isinstance(p_,dict) else None; x_=str(kind).split(':',3)
    try: s_,n_=WAITS[x_[0]](x_,a_ if isinstance(a_,dict) else {}); return set(s_),n_
    except Exception: return {'?'},'main'
def mode_of(kind): return MODE_OF.get(str(kind)) or ('experiment' if str(kind).startswith('route:experiment:') else None)
def last_word(n_,why='',sleeve=None,route=None,module=None,act=None,of=None,only=None,sync=True,subj=()):
    """a click that lowers risk is the owner's last word: a request of his that still waits its 24 hours to raise the same thing is cancelled, or it would come
    into force a day after he ended it. V0.11 last checks (S2E-E1): by the one table: act = a line of WORDS (or sleeve, module, route: the one he lowered; of: a setting's full name), and every kind of
    WAITS that is about the same thing ends, in the account n_ (None: in all). only(kind, request): which of them. Returns the kinds that ended. Called before the act where a due request could come in between.
    A cancel that fails does not stop the act it goes with (later_word does not let such a request in). Cancelling lowers risk: at once. engine_safety.route_last_word off: the requests of before"""
    w_=WORDS.get(act) or ((),''); why=why or w_[1]; S_=set(w_[0])|set(subj)|{s_ for s_ in (sleeve,module) if s_}|({ROUTE_SUBJ.get(route,route)} if route else set())|({'set:'+str(of)} if of else set()); out_=[]
    if not ES('route_last_word',True):
        if act: return []
        s_=sleeve or module
        for k_ in ([f'module:{s_}:{n_}',f'sleeve:{s_}:{n_}']+([f'raise:{n_}',f'harvest_real:{n_}']+loop_waiting(n_) if s_=='harvest' else []) if s_ else [])+([f'route:{route}:{n_}'] if route else []): gov_cancel(k_,why)
        return []
    for k_,p_ in list((_gov_load().get('pending') or {}).items()):
        s_,a_=wait_on(k_,p_)
        if not (S_&s_ or ('*' in S_ and not any(q_.startswith('set:') or q_ in ('exec_wait','glide') for q_ in s_))) or (None not in (n_,a_) and a_!=n_) or (only is not None and not only(k_,p_)): continue
        try:
            if gov_cancel(k_,why,sync=sync).get('cancelled'): out_.append(k_)
        except Exception as e_: log('last word',k_,repr(e_)[:160])
    return out_
def word_note(o_):
    """the answer of a click says in one sentence which waiting requests it ended (gov_cancel notes them for the POST that runs: LWT)"""
    L_=getattr(LWT,'ended',None); LWT.ended=None
    if not L_ or not isinstance(o_,dict) or not ES('route_last_word',True): return o_
    k0_='note' if o_.get('ok') is not False else 'error'; t0_=str(o_.get(k0_) or ''); o_=dict(o_,ended=[k_ for k_,_ in L_]); L_=[h_ for k_,h_ in L_ if not (k_.startswith('harvest_real:') and 'קציר הטווח לכסף אמיתי בוטלה' in t0_)]
    if not L_: return o_
    t_='הבקשה שהמתינה בוטלה, כי מה שעשית עכשיו מאוחר ממנה: '+L_[0] if len(L_)==1 else f'{len(L_)} בקשות שהמתינו בוטלו, כי מה שעשית עכשיו מאוחר מהן: '+'; '.join(L_)
    return dict(o_,**{k0_:(t0_+(' ' if not t0_ or t0_[-1] in '.!?' else '. ')+t_+'.').strip()})
def _num1(x_):
    try: x_=float(x_); return x_ if x_==x_ and not isinstance(x_,bool) else None
    except (TypeError,ValueError): return None
def harvest_asks(k_,p_):
    """the numbers a waiting request brings into the harvest (what it does not name stays as it is set)"""
    a_=p_.get('args') if isinstance((p_ or {}).get('args'),dict) else {}
    if str(k_).startswith('loop:'): a_=dict(budget=((LOOP.st.get('pending') or {}).get(str(a_.get('id') or '')) or {}).get('budget'))
    return {q_:_num1(a_.get(q_)) for q_ in ('budget','max_loss_pct','depth')} if str(k_).startswith(('harvest_real:','raise:','loop:')) else {}
def harvest_now(b_):
    """the harvest's numbers as they are set now"""
    h_=b_.st.get('harvest') or {}; R_=h_.get('real') or {}
    return dict(budget=_num1(R_.get('budget_in') if R_ and h_.get('mode') in ('real','paused') else h_.get('budget')),max_loss_pct=_num1(h_.get('max_loss_pct')),depth=_num1(h_.get('depth')))
def harvest_word(b_,b,now_=None,ask=None):
    """the harvest's form (the live page, the control page, the API). Before the act: off, paper or paused ends every request that raises it. After it was taken (now_: the numbers of before it): a budget under
    the one of before ends them too, and a number under the one a request carries ends that request. ask: the answer to a request for real money that he makes now: it is no act on today's harvest, only its own
    numbers count (and, when it was refused, the one it was to replace)"""
    m_=b.get('mode')
    if ask is None and now_ is None: return last_word(b_.name,act='harvest_'+m_) if m_ in ('off','shadow','paused') else []
    N_={q_:_num1(b.get(q_)) for q_ in ('budget','max_loss_pct','depth')}
    if (ask is not None and ask.get('need_confirm')) or not any(v_ is not None for v_ in N_.values()): return []
    lo_=ask is None and None not in (N_['budget'],now_['budget']) and N_['budget']<now_['budget']-.005
    def f_(k_,p_):
        if ask is not None and ask.get('ok') and k_.startswith('harvest_real:'): return False          # (his own request, just made)
        W_=harvest_asks(k_,p_); return lo_ or any(N_[q_] is not None and v_ is not None and N_[q_]<v_-1e-9 for q_,v_ in W_.items())
    return last_word(b_.name,act='harvest_less',only=f_)
def harvest_merge(b_,b):
    """a second request for the harvest in real money while one waits: what it does not name stays as the first one had it"""
    p_=(_gov_load().get('pending') or {}).get('harvest_real:'+b_.name)
    if not p_ or not ES('route_last_word',True): return b
    a_=p_.get('args') or {}; return dict(b,**{q_:a_.get(q_) for q_ in ('budget','max_loss_pct','depth') if b.get(q_) is None and a_.get(q_) is not None})
def harvest_over(b_,b):
    """gov_request's over for that second request: 'clock' when a number of it is lower and none is larger (its numbers replace the first one's, whose time stays), 'new' when one is lower and another
    larger (24 hours of its own), else 'same', as before. A number that was never set counts as what the harvest does without it (LV.HV_DEF, one resting buy). None = engine_safety.route_last_word is off"""
    D_=dict(budget=float(LV.HV_DEF['budget']),max_loss_pct=float(LV.HV_DEF['max_loss_pct']),depth=1.)
    def f_(p_):
        now_=harvest_now(b_); W_=harvest_asks('harvest_real:',p_); x_=[(_num1(b.get(q_)),next((v_ for v_ in (W_[q_],now_[q_]) if v_ is not None),D_[q_])) for q_ in now_]; x_=[v_ for v_ in x_ if v_[0] is not None]
        return 'same' if not any(n_<w_-1e-9 for n_,w_ in x_) else 'new' if any(n_>w_+1e-9 for n_,w_ in x_) else 'clock'
    return f_ if ES('route_last_word',True) else None
def subj_now(s_,b_):
    """what one subject is now (kept in a request when it is asked for, and asked again when it comes due); None = the journal or the act itself says it (no state to compare)"""
    if s_.startswith('set:'):
        sc_,k_=_rules_scope(s_[4:]); return dict(key=s_[4:],value=_rules_now(sc_,k_,b_.name if b_ is not None else 'main')) if sc_ else None
    if b_ is None: return None
    if s_=='mode': return dict(core_mode=b_.st.get('core_mode','v7'))
    if s_ not in LV.MODULES or not hasattr(b_,'_mod_facts'): return None
    f_=b_._mod_facts(s_); c_=((b_.st.get('ctl') or {}).get('sl') or {}).get(s_) or {}; o_=dict(off=bool(f_.get('off')),stopped=bool(c_.get('stopped') or c_.get('stopping')))
    if s_=='harvest': o_.update(mode=f_.get('mode'),budget=harvest_now(b_)['budget'])
    if s_=='swing': o_.update(ok=bool(f_.get('ok')))
    if s_=='lab': o_.update(rules=f_.get('rules'))
    return o_
def wait_was(kind,args):
    """kept in every request when it is asked for: the journal's last line then (seq) and what its subjects were (later_word)"""
    S_,n_=wait_on(kind,dict(args=args)); b_=ACCTS.get(n_ or 'main') or (LVB if n_ in (None,'main') else None); o_=dict(t=round(time.time(),3))          # (t: 'asked' is a whole second, which can lie before what he did just before he asked)
    try: o_['seq']=int(ALG._tail(ALG.jpath(getattr(b_,'home',HOME)))[0])
    except Exception: pass
    try: o_['revoked']={r_:a_.get('t') for r_,a_ in (env_approvals(n_ or 'main') if b_ is not None and S_&set(ROUTE_SUBJ.values()) else {}).items() if a_.get('state')=='revoked'}
    except Exception: pass
    for s_ in sorted(S_):
        try: x_=subj_now(s_,b_)
        except Exception as e_: x_=None; log('governance','state asked in',s_,repr(e_)[:120])
        if x_ is not None: o_[s_]=x_
    return o_
HV_RANK=dict(off=0,shadow=1,paused=2,real=3)
def _line_word(k_,p_,S_,d_,was_):
    """one later line of the audit journal: in words, the owner's act in it that lowers what the request raises; None = there is none. was_: the line before it of the same module"""
    op_,s_=d_.get('op'),str(d_.get('sleeve') or '')
    if op_=='stop': return 'עצרת את המסלול' if s_ in S_ else None
    if op_=='demote': return 'הורדת את המסלול' if ROUTE_SUBJ.get(str(d_.get('route'))) in S_ else None
    if d_.get('by')!='owner': return None
    if op_=='loss_stop': return WORDS['loss_stop_on'][1] if d_.get('act')=='mode' and d_.get('mode')=='on' and 'set:live.safety.loss_stop' in S_ else None
    if op_=='mod_shadow': return 'העברת את המסלול לצל' if s_ in S_ else None
    if op_!='mod_set': return None
    if s_=='core':
        if 'mode' in S_ and d_.get('core_mode')!=mode_of(k_) and (d_.get('core_mode')!=was_.get('core_mode') or d_.get('exp')==was_.get('exp')): return WORDS['core_mode'][1]          # (the same mode chosen once more is his word too)
        return 'עצרת את הניסוי' if 'experiment' in S_ and ((d_.get('exp') or {}).get('state')=='off' and (was_.get('exp') or {}).get('state')=='on' or d_.get('core_mode')!='experiment'==was_.get('core_mode')) else None
    if s_ not in S_: return None
    if s_=='swing': return WORDS['swing_off'][1] if d_.get('ok') is False else None
    if s_=='lab': return WORDS['lab_less'][1] if set(was_.get('rules') or [])-set(d_.get('rules') or []) else None
    if s_=='harvest':
        if set(d_.get('sell') or [])-set(was_.get('sell') or []): return WORDS['harvest_sell_all'][1]
        m_=d_.get('mode'); same_=all(d_.get(q_)==was_.get(q_) for q_ in ('mode','budget_set','budget','max_loss_pct','depth','shadow_budget','stop','held'))
        if m_ in ('off','shadow','paused') and (same_ or m_!=was_.get('mode')): return WORDS['harvest_'+m_][1]
        n_=lambda x_,q_: _num1((x_ or {}).get(q_)); W_=harvest_asks(k_,p_)
        lo_=lambda q_: None not in (n_(d_,q_),n_(was_,q_)) and n_(d_,q_)<n_(was_,q_)-1e-9
        if lo_('budget_set') or lo_('budget') or any(W_.get(q_) is not None and n_(d_,f_) is not None and n_(d_,f_)!=n_(was_,f_) and n_(d_,f_)<W_[q_]-1e-9 for q_,f_ in (('budget','budget_set'),('max_loss_pct','max_loss_pct'),('depth','depth'))): return WORDS['harvest_less'][1]
    return None
def _state_word(k_,s_,was_,now_,b_,aud_):
    """the same from the state, for what has no line of its own in the journal (a setting), and for a module when the journal is off. A module that the bot itself lowered (its loss cap, the loop) is asked
    about by the request's own checks, as before"""
    if s_.startswith('set:'):
        a_,w_=now_.get('value'),was_.get('value'); up_=lambda x_,y_: rules_loosens(s_[4:],x_,y_,getattr(b_,'name','main'))[0]
        return 'הידקת מאז את אותה הגדרה' if not POL.same_value(a_,w_) and up_(a_,w_) and not up_(w_,a_) else None
    if aud_: return None
    if s_=='mode': return WORDS['core_mode'][1] if now_.get('core_mode')!=was_.get('core_mode') and now_.get('core_mode')!=mode_of(k_) else None
    lo_=(now_.get('off') and not was_.get('off')) or (now_.get('stopped') and not was_.get('stopped')) or (was_.get('ok') and not now_.get('ok') and s_=='swing') or bool(set(was_.get('rules') or [])-set(now_.get('rules') or [])) or \
        HV_RANK.get(now_.get('mode'),9)<HV_RANK.get(was_.get('mode'),0) or (None not in (_num1(was_.get('budget')),_num1(now_.get('budget'))) and _num1(now_.get('budget'))<_num1(was_.get('budget'))-.005)
    return 'המסלול הורד מאז' if lo_ else None
def later_word(k_,p_):
    """the second line of defence (V0.11 last checks, S2E-E1; engine_safety.route_last_word), when a request comes due: an act of the owner made after he asked for it that lowers the same thing, by the audit
    journal, by the approvals and by the state it was asked in (p_['was']): in words, with its time; None = there is none, and the request goes on to its own checks. It holds also when the act came through a
    door that did not end the request, when that cancel failed, and when an older copy of governance.json came back by itself (a restored backup brings
    the older journal back too: restored_waits_end)"""
    if not ES('route_last_word',True) or not (p_ or {}).get('asked'): return None
    try:
        S_,n_=wait_on(k_,p_); b_=ACCTS.get(n_ or 'main') or (LVB if n_ in (None,'main') else None); w_=p_.get('was') if isinstance(p_.get('was'),dict) else {}; t0_=float(w_.get('t') or p_['asked']); rv_=w_.get('revoked'); aud_=ALG.on(conf.get('enforce'))
        L_=ALG.entries(b_.home,acct=b_.name,kinds=('sleeve',)) if b_ is not None and aud_ else []; q0_=w_.get('seq'); cut_=q0_ if q0_ is not None and L_ and int(ALG._tail(ALG.jpath(b_.home))[0])>=int(q0_) else None; was_={}
        for x_ in L_:          # (the journal's own order counts, not the clock; a journal that is shorter than it was then: the time)
            d_=x_.get('data') or {}; s_=str(d_.get('sleeve') or '')
            if (int(x_.get('seq') or 0)>int(cut_) if cut_ is not None else float(x_.get('t') or 0.)>t0_) and (h_:=_line_word(k_,p_,S_,d_,was_.get(s_) or {})): return f"{h_} אחרי שביקשת אותה ({str(x_.get('ts') or '')[:16].replace('T',' ')} UTC)"
            if d_.get('op') in LV.MOD_OPS: was_[s_]=d_
        for r_,a_ in (env_approvals(n_ or 'main') if b_ is not None else {}).items():
            if ROUTE_SUBJ.get(r_) in S_-{'core'} and a_.get('state')=='revoked' and (r_ not in rv_ or float(a_.get('t') or 0.)>float(rv_[r_] or 0.) if isinstance(rv_,dict) else float(a_.get('t') or 0.)>t0_): return 'ביטלת את האישור של המסלול אחרי שביקשת אותה'
        for s_ in S_:
            if isinstance(w_.get(s_),dict) and (n1_:=subj_now(s_,b_)) and (h_:=_state_word(k_,s_,w_[s_],n1_,b_,aud_)): return h_+' (אחרי שביקשת אותה)'
    except Exception as e_: log('governance','later word',str(k_)[:40],repr(e_)[:160])          # (one that cannot be read blocks nothing by itself: the request's own checks go on)
    return None
def gov_still():
    """inside the apply of a due request: is it still the one that waits? Asked again under the account's lock right before the change, so a click that ended it meanwhile stays the last word"""
    d_=getattr(LWT,'due',None); return d_ is None or not ES('route_last_word',True) or _gov_same(*d_)
GOV_GONE=dict(ok=False,code='gone',error='הבקשה בוטלה בינתיים')
def exp_waits_end():
    """V0.11 FINB (S2C-B6, engine_safety.route_last_word): a waiting request for an experiment ends with the experiment, however it ended (its loss cap, its end, another one
    in its place, the core taken off it), not only by the owner's stop: starting it again asks anew. Every minute, before the requests that came due (gov_tick)"""
    if not ES('route_last_word',True): return
    for k_,p_ in list((_gov_load().get('pending') or {}).items()):
        if not str(k_).startswith('route:experiment:'): continue
        b_=ACCTS.get(str(k_).split(':',2)[2])
        if b_ is None: continue          # (its account is gone: _gov_route_apply refuses it)
        X_=(b_.st or {}).get('experiment') or {}; id_=(((p_ or {}).get('args') or {}).get('limits') or {}).get('idea'); on_=X_.get('state')=='on' and b_.st.get('core_mode')=='experiment'
        if on_ and id_ in (None,str(X_.get('id'))): continue
        gov_cancel(k_,f"הניסוי {id_ or X_.get('id') or ''} כבר לא פעיל: "+(f"ניסוי אחר ({X_.get('id')}) פועל במקומו" if on_ else str(X_.get('stopped') or 'הליבה כבר לא מריצה אותו'))+'. כדי להפעיל אותו שוב צריך לבקש מחדש')
def restored_waits_end():
    """V0.11 last look (RULES-1, engine_safety.route_last_word): a restored backup brings back the requests that waited when it was made, also those he ended or refused since, and
    with them the older journal, so nothing shows his later word. Every request that was asked for before the restore ends, and he asks again for what he still wants (real money is
    off after a restore as well). A weekly copy has no account in it and brings no request back. Every minute, before the requests that came due (gov_tick)"""
    if not ES('route_last_word',True): return
    try:
        with open(f'{HOME}/state/restored.json',encoding='utf-8') as f_: r_=json.load(f_)
    except FileNotFoundError: return
    if not isinstance(r_,dict) or r_.get('offsite') or not r_.get('applied'): return
    t_=pd.Timestamp(str(r_['applied'])[:19],tz='UTC').timestamp()          # (this and the request's time are kept in whole seconds: hence the second more)
    for k_,p_ in list((_gov_load().get('pending') or {}).items()):
        if float((p_ or {}).get('asked') or 0.)<t_+1.: gov_cancel(k_,f"שוחזר גיבוי מ-{str(r_.get('backup_created') or '')[:16].replace('T',' ')}, והבקשה הגיעה איתו. אם אתה עדיין רוצה אותה, בקש שוב")
def envelope_word(was_,now_):
    """(S2E-E1) the loop's envelope turned off, or without the harvest: its promotions and the steps of its ladder that wait end, in every account; made smaller: the ones that ask for more than it gives now"""
    if not now_.get('on') or 'harvest' not in (now_.get('allowed') or []): return last_word(None,act='envelope_off')
    lim_=_num1(now_.get('per_family_usd')) or 0.
    return last_word(None,act='envelope_less',only=lambda k_,p_: (harvest_asks(k_,p_).get('budget') or 0.)>lim_+.01)
def loop_waiting(n_):
    """the waiting approvals of the loop's promotions of this account (V0.11 stage 2, S2E)"""
    acct_=lambda p_: str((p_.get('args') if isinstance(p_,dict) and isinstance(p_.get('args'),dict) else {}).get('acct') or 'main')          # (a request of the wrong shape counts as the main account's: ended, never an error in a stop)
    return [k_ for k_,p_ in (_gov_load().get('pending') or {}).items() if str(k_).startswith('loop:') and acct_(p_)==n_]
def raises_end(why,acct=None):
    """every waiting start of a sleeve and approval of a route (of one account, or of all) ends with a stop of everything, an emergency sale or the account's
    removal, as the waiting harvest requests do (engine_safety.gov_stop_ends). Never raises: a sale does not wait for it"""
    try:
        if ES('route_last_word',True): last_word(acct,why,act='stop',only=lambda k_,p_: not str(k_).startswith('harvest_real:'),sync=False); return          # V0.11 last checks (S2E-E1): by the one table (the harvest's own request: its callers)
        for k_ in [k_ for k_ in (_gov_load().get('pending') or {}) if str(k_).startswith(('sleeve:','route:','module:','hv_release:','raise:')) and (acct is None or str(k_).rsplit(':',1)[-1]==acct)]: gov_cancel(k_,why,sync=False)
        for k_ in [k_ for k_ in (_gov_load().get('pending') or {}) if (str(k_).startswith('authority:') or k_=='ai_off') and acct in (None,'main')]: gov_cancel(k_,why,sync=False)          # S2E fix round: the authority acts on the main account
        for k_ in [k_ for n_ in ([acct] if acct is not None else list(ACCTS)) for k_ in loop_waiting(n_)]: gov_cancel(k_,why,sync=False)          # V0.11 stage 2 (S2E)
    except Exception as e_: log('raises_end',repr(e_)[:160])
def env_route_set(b):
    """the control page: approve or renew a route, or end its approval. Renewing one that is still in force keeps today's risk: at once. A new one, one
    whose approval ended, and the step of the target back up at once raise risk: the 24-hour governance. Ending one: at once."""
    r_=str(b.get('route') or ''); n_=str(b.get('acct') or 'main')
    if r_ not in ENVL.ROUTES and r_!='envelope_step': return dict(ok=False,error='מסלול לא מוכר')
    if n_ not in ACCTS: return dict(ok=False,error='אין חשבון כזה')
    if not ALG.on(conf.get('enforce')): return dict(ok=False,error='יומן הביקורת כבוי (enforce.audit): אי אפשר לרשום אישור')
    he_=ENVL.ROUTES.get(r_,{}).get('he') or 'עלייה חזרה ליעד של V7 בבת אחת'
    if b.get('revoke'):
        if r_=='envelope_step': return dict(ok=True) if ES('route_last_word',True) and last_word(n_,'האישור בוטל',route=r_) else dict(ok=False,error='אין מה לבטל')          # (V0.11 last checks, S2E-E1: the request of the step that waits)
        last_word(n_,'האישור בוטל',route=r_); out_=route_approval(r_,n_,'page',revoke=True); override_note(n_,'route_revoke',dict(route=r_),out_); return out_
    if not consent_ok('route_approve',b): return dict(ok=False,error=consent_err('route_approve'),need_confirm=True)
    dm_=r_ in ((((ACCTS[n_].st or {}).get('harm') or {}).get('demoted')) or {})
    if ES('route_last_word',True) and isinstance(b.get('seen'),dict) and r_!='envelope_step' and b['seen']!=(route_limits(r_,n_) or {}):          # the numbers of the confirm window are the ones he approves
        return dict(ok=False,code='changed',error=f"המספרים של המסלול השתנו מאז שהדף נטען (עכשיו: {route_he(r_,route_limits(r_,n_)) or 'אין'}). לא נרשם דבר; קרא את השורה שוב ואשר.")
    A_=env_approvals(n_)
    if (A_.get(r_) or {}).get('state')=='ok' and not dm_ and not route_more(r_,n_,A_):
        out_=route_approval(r_,n_,'page'); override_note(n_,'route_renew',dict(route=r_),out_); return dict(route_done(r_,out_),renewed=True)
    if not gov_delay_on(): out_=route_approval(r_,n_,'page'); override_note(n_,'route_approve',dict(route=r_),out_); return route_done(r_,out_)
    return route_ask(r_,n_)
def route_done(route,r_):
    """the page's answer to an approval that is in force now: its numbers, until when, and the waiting request it ended (V0.11 S2C second fix round)"""
    if not (r_ or {}).get('ok') or not ES('route_last_word',True): return r_
    t_=route_he(route,r_.get('limits')) if r_.get('limits') else ''
    return dict(r_,note=(f'בתוקף עכשיו: {t_}' if t_ else 'בתוקף עכשיו')+(f", עד {time.strftime('%Y-%m-%d',time.gmtime(float(r_['expires'])))}" if r_.get('expires') else '')+(f". הבקשה שהמתינה בוטלה: {r_['dropped']}" if r_.get('dropped') else ''))
def _gov_route_apply(k_,p_):
    a_=p_.get('args') or {}
    if str(a_.get('acct') or 'main') not in ACCTS: return dict(ok=False,code='no_account',error='החשבון כבר לא קיים בבוט')
    return route_approval(str(a_.get('route') or ''),str(a_.get('acct') or 'main'),'governance:'+k_,limits=a_.get('limits'))          # the numbers he was shown when he asked
def env_view(name_):
    """the envelope of an account for the pages: the last plan's, and every route's approval"""
    b_=ACCTS.get(name_)
    if b_ is None: return None
    e_=dict(((b_.plan or {}).get('envelope')) or {}); A_=env_approvals(name_); act_=[]
    try: act_=env_active(b_)
    except Exception: pass
    real_=[x_.get('kind') for x_ in renewal_routes() if x_.get('acct')==name_]
    rows_=[dict(route=k_,he=v_['he'],real=bool(v_['kind'] in real_ or v_['where'] in act_),**{q_:(A_.get(k_) or {}).get(q_) for q_ in ('state','expires','src','delta_lots','turn_max','budget_usd','loss_cap_pct','idea')},say=route_say(k_,name_,A_),limits_he=route_he(k_,A_.get(k_)) if (A_.get(k_) or {}).get('state')=='ok' else '',wait=(route_wait(k_,name_) or {}).get('at_s'),wait_he=route_wait_he(k_,route_wait(k_,name_)),now=route_limits(k_,name_)) for k_,v_ in ENVL.ROUTES.items()]
    return dict(mode=EN('envelope'),plan={k_:e_.get(k_) for k_ in ('t','target','F','v7','accepted','codes','why','gap','applied','sleeves','manifest_ok','error')},routes=rows_,need=[r_['route'] for r_ in rows_ if r_['real'] and r_['state']!='ok'],step_wait=(route_wait('envelope_step',name_) or {}).get('at_s'),lots=float(POL.param('envelope.delta_lots',conf)))
# ---- V0.11 stage 2, batch S2C (T1, T5): the rule inventory, a sleeve stopped or started again, the owner's answer to a harm proposal
def sleeve_view(name_):
    b_=ACCTS.get(name_)
    if b_ is None or not hasattr(b_,'rule_facts'): return None
    try: return dict(inventory=PRM.inventory(dict(b_.rule_facts(),approvals=env_approvals(name_),ledger=PRM.ledger(b_.st))),ctl=b_.sleeve_ctl_view(),harm=b_.harm_view())
    except Exception as e_: return dict(error=repr(e_)[:160])
def sleeve_set(op_,b):
    """POST /api/sleeve/<op>: stop (lowers risk: at once), restart (raises it: a ticket and the 24-hour governance), harm (accept: demotes, at once; dismiss)"""
    n_=str(b.get('acct') or 'main'); b_=ACCTS.get(n_); s_=str(b.get('sleeve') or '')
    if b_ is None: return dict(ok=False,error='אין חשבון כזה')
    if op_=='stop':
        if not consent_ok('sleeve_stop',b): return dict(ok=False,error=consent_err('sleeve_stop'),need_confirm=True)
        pv_=b_.stop_preview(s_) if hasattr(b_,'stop_preview') else None; last_word(n_,'המסלול נעצר',sleeve=s_); r_=dict(b_.stop_sleeve(s_),preview=pv_); override_note(n_,'sleeve_stop',dict(sleeve=s_),r_); return r_
    if op_=='restart':
        c_=((b_.st.get('ctl') or {}).get('sl') or {}).get(s_)
        if not c_ or c_.get('state')=='ACTIVE': return dict(ok=False,error='המסלול לא עצור')
        if not consent_ok('sleeve_restart',b): return dict(ok=False,error=consent_err('sleeve_restart'),need_confirm=True)
        if not gov_delay_on(): r_=b_.restart_sleeve(s_,via='page'); override_note(n_,'sleeve_restart',dict(sleeve=s_),r_); return r_
        return gov_request('sleeve:'+s_+':'+n_,f'הפעלה מחדש של מסלול: {LV.SLEEVE_HE.get(s_,s_)}'+(f' ({n_})' if n_!='main' else ''),dict(sleeve=s_,acct=n_))
    if op_=='harm':
        if not consent_ok('harm_answer',b): return dict(ok=False,error=consent_err('harm_answer'),need_confirm=True)
        c_=((b_.st.get('harm') or {}).get('cards') or {}).get(str(b.get('stream') or '')) or {}; r_=b_.harm_answer(str(b.get('stream') or ''),bool(b.get('accept')))
        if b.get('accept') and r_.get('ok'): last_word(n_,'המסלול הורד',sleeve=c_.get('stream') if c_.get('stream') in LV.LS_SLEEVES else None,route=c_.get('route'))
        if b.get('accept') and r_.get('ok') and c_.get('route')=='experiment':          # the factory's idea ends with it, as from the page's own button
            try: fac().stop_experiment(str((b_.st.get('experiment') or {}).get('id') or ''),'הורד לפי שומר הנזק')
            except Exception as e_: log('harm answer','factory',repr(e_)[:160])
        override_note(n_,'harm_answer',dict(stream=b.get('stream'),accept=bool(b.get('accept'))),r_); return r_
    return dict(ok=False,error='פעולה לא מוכרת')
# ---- V0.11 stage 2, batch S2E (the owner's request, task 60): the modules between real money and shadow, their paper twins, the one list of proposals
TWL=TW.Layer(HOME,ACCTS,lambda: EN('twins'),log=lambda *a: log(*a)); TW.CONF=conf; PROPP=f'{HOME}/state/proposals.json'
def twin_trial(s_):
    """a module that goes on trading on paper is a forward test: it is counted once in the register of trials, so a later proposal shows it"""
    try: TRL.add('test','twins',s_,'user',key=f'test|twins|{s_}',note='מסלול בצל, נמדד על הנייר מול מזומן')
    except Exception as e_: log('trials',repr(e_)[:160])
def _mod_he(s_,n_): return LV.SLEEVE_HE.get(s_,s_)+(f' ({n_})' if n_!='main' else '')
def module_set(op_,b):
    """POST /api/module/<op>: shadow (lowers risk: at once), real and release (raise it: the approval and the 24-hour governance), answer (a proposal: what it does
    goes the same two ways)"""
    n_=str(b.get('acct') or 'main'); b_=ACCTS.get(n_); s_=str(b.get('module') or '')
    if op_=='answer': return proposal_answer(b)
    if b_ is None or not hasattr(b_,'module_shadow'): return dict(ok=False,error='אין חשבון כזה')
    if op_=='shadow':
        if not consent_ok('module_shadow',b): return dict(ok=False,error=consent_err('module_shadow'),need_confirm=True)
        last_word(n_,'המסלול הועבר לצל',module=s_); r_=b_.module_shadow(s_,why='העברת לצל בדף הכללים')
        if r_.get('ok') and not r_.get('already'): twin_trial(s_)
        override_note(n_,'module_shadow',dict(module=s_),r_); return r_
    if op_=='real':
        if s_=='harvest':
            b=harvest_merge(b_,b); bud_=b.get('budget'); pre_=lambda: b_.module_real_why('harvest') or b_.hv_real_check(budget=bud_) or b_.hv_value_check(max_loss_pct=None,depth=None)
            if not consent_ok('module_real',b): return dict(ok=False,error=consent_err('module_real'),need_confirm=True)
            if gov_delay_on(): r_=gov_request('harvest_real:'+n_,'קציר טווח חוזר לכסף אמיתי'+(f' ({n_})' if n_!='main' else ''),dict(acct=n_,mode='real',budget=bud_,confirm=True,**{q_:b[q_] for q_ in ('max_loss_pct','depth') if b.get(q_) is not None}),pre=pre_,over=harvest_over(b_,b)); harvest_word(b_,b,ask=r_)          # V0.11 last checks (S2E-E1): one with a smaller budget comes in place of the one that waits
            else:
                e_=pre_(); r_=dict(ok=False,error=e_) if e_ else b_.hv_owner_real(mode='real',budget=bud_,confirm=CNSN.CLICK)
                if r_.get('ok'): route_click_approval('harvest_real',n_)
            override_note(n_,'module_real',dict(module=s_),r_); return r_
        if not consent_ok('module_real',b): return dict(ok=False,error=consent_err('module_real'),need_confirm=True)
        if not gov_delay_on():
            r_=b_.module_real(s_,via='page'); override_note(n_,'module_real',dict(module=s_),r_)
            if r_.get('ok') and s_ in ('swing','lab'): r_=route_note(r_,route_click_approval({'swing':'swing','lab':'lab_rule'}[s_],n_))
            return r_
        return gov_request('module:'+s_+':'+n_,f'מסלול חוזר מצל לכסף אמיתי: {_mod_he(s_,n_)}',dict(module=s_,acct=n_),pre=lambda: b_.module_real_why(s_))
    if op_=='release':
        if not consent_ok('hv_release',b): return dict(ok=False,error=consent_err('hv_release'),need_confirm=True)
        h_=b_.modules_view()['hold']; u_=float(h_.get('value') or 0.)
        if u_<.01: return dict(ok=False,error='לקציר אין כסף ששמור בצד')
        if not gov_delay_on(): r_=b_.hv_move_release(u_,via='page'); override_note(n_,'hv_release',dict(usd=round(u_,2)),r_); return r_
        return gov_request('hv_release:'+n_,f'הכסף של הקציר עובר לליבה: עד {u_:.2f}$'+(f' ({n_})' if n_!='main' else ''),dict(acct=n_,usd=round(u_,2)))
    return dict(ok=False,error='פעולה לא מוכרת')
def _gov_module_apply(k_,p_):
    """what the owner approved 24 hours ago: a module back in real money, the harvest's money to the core, a promotion of the loop, a step of its ladder. Every one
    is checked again now, in the request's own account"""
    a_=p_.get('args') or {}; n_=str(a_.get('acct') or 'main'); b_=ACCTS.get(n_)
    if b_ is None: return dict(ok=False,code='no_account',error='החשבון כבר לא קיים בבוט')
    lk_=getattr(b_,'lock',None) or _NoLock()          # V0.11 last checks (S2E-E1): a click that ended the request while it was applied stays the last word (gov_still, under the account's lock)
    if k_.startswith('module:'):
        with lk_: return b_.module_real(str(a_.get('module') or ''),via='governance') if gov_still() else dict(GOV_GONE)
    if k_.startswith('hv_release:'):
        with lk_: return b_.hv_move_release(a_.get('usd'),via='governance') if gov_still() else dict(GOV_GONE)
    if b_._hard(): return dict(ok=False,code='halt',error='המסחר בחשבון עצור, ולכן הקציר לא הועלה')
    if k_.startswith('loop:'): return LOOP.accept(str(a_.get('id') or ''),CNSN.CLICK,ACCTS,owner=True,still=gov_still)
    e_=LOOP.raise_holds(budget=(((b_.st.get('demote_props') or {}).get('harvest_up') or {}).get('kw') or {}).get('budget'))          # S2E fix round: the ladder's reason, asked again now, a day after his yes
    if e_: return dict(ok=False,code='reason',error='הסולם לא היה מעלה עכשיו: '+e_)
    with lk_: r_=b_.raise_answer(True,confirm=CNSN.CLICK) if gov_still() else dict(GOV_GONE)
    if r_.get('ok'): LOOP.raised(n_,r_.get('step'),r_.get('budget'))
    return r_
def cand_missing(f_,v_,U_,name_='main'):
    """V0.11 stage 2 (S2E fix round): what stands between a family that passed the loop's test and real money now, in words; None when it is there already"""
    rt_=v_.get('route'); A_=LOOP.st.get('authority') or {}; u_=U_.get(f_) or {}; b_=ACCTS.get(name_) or LVB
    if rt_=='harvest':
        h_=((b_.st.get('harvest') if b_ is not None else None) or {}); E_=LOOP.st.get('envelope') or {}
        if h_.get('mode')=='real': return None
        x_=([] if E_.get('on') and 'harvest' in (E_.get('allowed') or []) else ['המעטפת של הלולאה כבויה, או שהקציר לא בתוכה (דף הלולאה)'])+([] if h_.get('confirmed') else ['הקציר עוד לא אושר אצלך בכסף אמיתי פעם אחת'])
        l_=next((d_ for d_ in reversed(LOOP.st.get('decisions') or []) if d_.get('family')=='hv_shadow' and d_.get('account') in (None,name_)),None)
        if not x_ and l_ and str(l_.get('action')).startswith(('blocked','left_as')): x_=[str(l_.get('text'))[:260]]
        return 'חסר: '+('; '.join(x_) if x_ else 'ההחלטה השבועית הבאה של הלולאה')+'. אפשר גם להחזיר את הקציר בעצמך בטבלת המסלולים, או בדף החשבון.'
    if f_=='v7v' and (b_ is not None and b_.st.get('core_mode')=='conservative'): return None
    if (f_=='ai' and (AIB.st.get('authority') or {}).get('on')) or f_ in ((A_.get('champion') or {}).get('f'),(A_.get('experiment') or {}).get('f'),A_.get('hv_variant')) or (f_=='alloc' and A_.get('gates')): return None if A_.get('on') or f_=='ai' else 'חסר: הסמכות כבויה (דף הלולאה)'
    if rt_=='margin': return 'חסר: המרג\'ין מוקפא בגרסה הזו; הסולם שלו רק מציע, בדף המרג\'ין.'
    if u_.get('channel') in ('follow','route') and u_.get('channel') and f_ not in ('v7','hv_h'):
        if u_.get('channel')=='follow' and f_ in LOOP.FOLLOW_NOT: return PRP.NO_ROUTE
        ch_=LOOP.champion() if u_.get('channel')=='follow' or f_=='alloc' else None
        if f_=='alloc' and A_.get('on') and not A_.get('frozen'): return 'חסר: הריצה היומית הבאה של הסמכות.'
        if not A_.get('on'): return 'חסר: הסמכות כבויה, והיא הדרך שלו לכסף אמיתי (דף הלולאה)'+('; ניסוי בכסף קטן מתחילים גם בדף המפעל' if f_.startswith('fx_') else '; מצב הליבה השמרני נבחר גם בדף החשבון' if f_=='v7v' else '; אישור נפרד יש גם בדף מוח ה-AI' if f_=='ai' else '')+'.'
        if A_.get('frozen'): return 'חסר: הסמכות קפואה עד שתשחרר אותה.'
        if u_.get('channel')=='follow' and ch_ and ch_[0]!=f_: return f'חסר: הליבה עוקבת רק אחרי המועמד עם ה-t הגבוה ביותר (עכשיו: {ch_[0]}).'
        if u_.get('channel')=='follow' and not ch_: return 'חסר: החשיפה היומית שלו לא נרשמת, ולכן הליבה לא יכולה לעקוב אחריו.'
        return 'חסר: '+str(u_.get('needs') or 'הריצה היומית הבאה של הסמכות')+'.'
    return PRP.NO_ROUTE
def cand_rows(auth_,accts_):
    """every candidate of the loop that no other row of the list carries and that is not in real money already (S2E fix round: a candidate whose route is off had no row at all)"""
    V_=LOOP.st.get('verdicts') or {}; C_={f_:v_ for f_,v_ in V_.items() if (v_ or {}).get('verdict')=='מועמד לקידום'}
    if not C_: return []
    try: U_={r_['key']:r_ for r_ in influence_view()['rows'] if r_.get('kind')=='family'}
    except Exception as e_: U_={}; log('proposals','influence',repr(e_)[:160])
    kd_={str(p_.get('kind')) for p_ in auth_}; has_={p_.get('f') for p_ in auth_}|({'v7v'} if 'cons_on' in kd_ else set())|({'alloc'} if 'gates_on' in kd_ else set())|({'ai'} if 'ai' in kd_ else set())
    if any((p_ or {}).get('state')=='waiting' for p_ in (LOOP.st.get('pending') or {}).values()) or any(((a_.get('demote') or {}).get('harvest_up') or {}).get('state')=='waiting' for a_ in accts_.values()): has_.add('hv_shadow')
    out_=[]
    for f_,v_ in C_.items():
        if f_ in has_: continue
        m_=cand_missing(f_,v_,U_)
        if m_: out_.append(dict(family=f_,he=v_.get('label') or f_,why=v_.get('why'),day=LOOP.st.get('last_week'),missing=m_))
    return out_
def loop_pause_row(b_,md_):
    """the loop's own verdict 'pause' on a harvest in real money that the loop may not carry out (its envelope is off, or the harvest is not in it): a row of the list (S2E fix round)"""
    v_=(LOOP.st.get('verdicts') or {}).get('hv_real') or {}; E_=LOOP.st.get('envelope') or {}
    if md_.get('harvest')!='real' or v_.get('verdict')!='להשהות' or (E_.get('on') and 'harvest' in (E_.get('allowed') or [])): return None
    if time.time()-float((PRP.load(PROPP).get('lpause:'+b_.name) or {}).get('t') or 0)<28*86400: return None          # his no holds for 28 days, as for a pause the loop proposes (auto_pause)
    return dict(why=v_.get('why'),day=LOOP.st.get('last_week'),missing='המעטפת שלה כבויה' if not E_.get('on') else 'הקציר לא במעטפת שלה')
def proposals_facts():
    """what the list is built of (proposals.build): the harm monitors, the pauses and raises that wait, the paper results of the modules in shadow, the loop, the authority, the harvest gate's
    G1, the move policy's shadow records"""
    A_={}
    for n_,b_ in list(ACCTS.items()):
        if not hasattr(b_,'modules_view'): continue
        md_={m_: b_.module_state(m_) for m_ in LV.MODULES}
        D_=dict(b_.st.get('demote_props') or {}); g_=LOOP.raise_holds(full=False) if (D_.get('harvest_up') or {}).get('state')=='waiting' else None
        if g_: D_['harvest_up']=dict(D_['harvest_up'],gone=g_)          # S2E fix round: a raise whose reason is gone cannot be approved, and the row says why
        A_[n_]=dict(label=getattr(b_,'label',n_),sleeve_he=LV.SLEEVE_HE,modules={m_: v_ for m_,v_ in md_.items() if v_!='account'},harm=b_.harm_view().get('cards'),demote=D_,lpause=loop_pause_row(b_,md_),say={m_: b_.module_say(m_) for m_,v_ in md_.items() if v_ in ('real','paused')},
                    twin=dict(c1=TWL.verdict(n_)),paper={m_: PRP.benefit(TWL.paper(n_,m_)) for m_,v_ in md_.items() if v_=='shadow'})
    L_=LOOP.st; au_=(L_.get('authority') or {}); P_=[dict(p_,kind=k_) for k_,p_ in (au_.get('proposals') or {}).items() if not au_.get('frozen') or p_.get('dir')=='lower'] if au_.get('on') and _auth_asks() else []      # (S2E fix round: while the authority is frozen its lowering proposals stay)
    o_=L_.get('ai_off') or {}; E9_=(AIB.st.get('authority') or {}).get('end') or {}
    if o_.get('state')=='waiting' and (AIB.st.get('authority') or {}).get('on'):          # S2E fix round: the AI's authority may have been given on its own page: its row does not need the authority's card
        P_.append(dict(kind='ai_off',dir=ai_off_dir(E9_.get('v7')),since=o_.get('since'),src='הלולאה',he='סיום הסמכות של מוח ה-AI על יעד הליבה',text=ai_off_text()))          # (S2E second fix round: its direction and its numbers of now)
    try: tr_=dict(loop=TRL.count('loop'),twins=TRL.count('twins'))
    except Exception: tr_={}
    try: xw_=exec_prop()
    except Exception: xw_=None; log('exec proposal',traceback.format_exc()[-300:])
    return dict(now=time.time(),exec=xw_,accts=A_,trials=tr_,loop=[p_ for p_ in (L_.get('pending') or {}).values() if (p_ or {}).get('state')=='waiting'],auth=[dict(p_,route_he=auth_route_he(p_.get('kind'))) if p_.get('dir')!='lower' else p_ for p_ in P_],g1=HVG.view(L_),candidates=cand_rows(P_,A_),
                move=dict(mode=MMV.cfg_of(conf.get('move_policy')).get('mode'),by=MMV.summary([x_.dir for x_ in list(ACCTS.values())]+[f'{HOME}/state'])))
def proposal_answer(b):
    """the owner's click on a row of the list. No: the row leaves it until its evidence changes. Yes on a demotion: at once; on a promotion: the 24-hour governance"""
    id_=str(b.get('id') or ''); yes_=bool(b.get('accept')); rows_=PRP.build(proposals_facts(),PRP.load(PROPP)); x_=next((r_ for r_ in rows_ if r_['id']==id_),None)
    if x_ is None: return dict(ok=False,error='ההצעה כבר לא פתוחה')
    if not consent_ok('proposal_answer',b): return dict(ok=False,error=consent_err('proposal_answer'),need_confirm=True)
    if yes_ and not x_['yes']: return dict(ok=False,error='אין כאן מה לאשר')
    src_,_,k_=id_.partition(':'); n_=x_['acct']; b_=ACCTS.get(n_)
    if src_ in ('harm','pause','raise','twin','lpause') and b_ is None: return dict(ok=False,error='אין חשבון כזה')
    if src_=='harm':
        if yes_: last_word(n_,'המסלול הורד',sleeve=x_['module'] if x_['module'] in LV.MODULES else None)
        r_=b_.harm_answer(x_['module'],yes_,to='shadow') if x_['module'] in LV.MODULES else sleeve_set('harm',dict(acct=n_,stream=x_['module'],accept=yes_,confirm=CNSN.CLICK))
    elif src_=='pause':
        if yes_: last_word(n_,'המסלול הורד',module='harvest')
        r_=b_.demote_answer(yes_)
    elif src_=='lpause' and yes_:          # S2E fix round: the loop's verdict to pause, carried out by the owner: at once, with live.safety.module_moves off too
        last_word(n_,'המסלול הורד',module='harvest'); r_=b_.module_shadow('harvest',why='פסק הדין של הלולאה, באישור שלך',answer=True) if b_ is not None else dict(ok=False,error='אין חשבון כזה')
    elif not yes_:
        auth_sync(); r_=LOOP.reject(k_) if src_=='loop' else b_.raise_answer(False) if src_=='raise' else dict(ok=True) if src_!='auth' else AUTH.reject(k_) if k_!='ai_off' else dict(ok=True)
        if k_=='ai_off' and src_=='auth': LOOP.st['ai_off']=dict(LOOP.st.get('ai_off') or {},state='rejected',answered=time.time()); LOOP.save(); gov_cancel('ai_off','דחית את ההצעה')
        elif src_=='auth': gov_cancel('ai_authority' if k_=='ai' and _gov_by_auth((_gov_load().get('pending') or {}).get('ai_authority')) else 'authority:'+k_,'דחית את ההצעה')
        if src_ in ('loop','raise','exec_wait'): gov_cancel(id_,'דחית את ההצעה')
        if r_.get('ok'): PRP.dismiss(PROPP,id_,x_['sig'],time.time())
    elif src_=='raise':
        kw_=(((b_.st.get('demote_props') or {}).get('harvest_up') or {}).get('kw') or {}); r_=gov_request('raise:'+n_,x_['he'],dict(acct=n_,**kw_)) if gov_delay_on() else _gov_module_apply('raise:'+n_,dict(args=dict(acct=n_)))
    elif src_=='loop': r_=gov_request(id_,x_['he'],dict(acct=n_,id=k_)) if gov_delay_on() else _gov_module_apply(id_,dict(args=dict(acct=n_,id=k_)))
    elif src_=='auth' and k_=='ai_off': r_=dir_note(gov_request('ai_off',x_['he'],dict(next=lead_after('ai',((AIB.st.get('authority') or {}).get('end') or {}).get('v7'))['key'])) if x_['gov'] and gov_delay_on() else ai_off_apply(),b.get('gov') is False,x_['why']); r_.get('ok') and last_word('main',act='ai_off',only=lambda q_,p_: q_!='ai_off')          # (S2E second fix round: x_ was built now, so its direction is the one of now; gov: what the row on the page said)
    elif src_=='auth': r_=authority_approve(k_,CNSN.CLICK,seen=b.get('gov'))
    elif src_=='exec_wait':          # V0.11 FINB (OWN-1): a longer wait keeps an unfilled exit open longer: it waits the 24 hours; a shorter one holds at once
        a_=dict(acct='main',hours=x_['wait']['to'],was=x_['wait']['now']); r_=gov_request(id_,x_['he'],a_) if x_['gov'] and gov_delay_on() else _gov_exec_wait_apply(id_,dict(args=a_))
    elif src_=='twin':
        if x_['module']=='harvest':
            bi_=round(float((((b_.st.get('harvest') or {}).get('real')) or {}).get('budget_in') or 0.),2); r_=module_set('real',dict(acct=n_,module='harvest',budget=bi_ or None,confirm=CNSN.CLICK))
        else: r_=module_set('real',dict(acct=n_,module=x_['module'],confirm=CNSN.CLICK))
    else: r_=dict(ok=False,error='אין כאן מה לאשר')
    if yes_ and r_.get('ok') and src_ in ('harm','pause','lpause') and x_['module'] in LV.MODULES: twin_trial(x_['module'])
    override_note(n_,'proposal',dict(id=id_,accept=yes_),r_); return r_
def dir_note(r_,turned_,text_):
    """S2E second fix round (S2E-R3): the answer to a yes that waits 24 hours, for an act whose direction depends on the state: with the numbers of now (text_), and when the row he saw still said that his
    yes holds at once (turned_), that it raises the exposure by now"""
    if not (r_ or {}).get('pending'): return r_
    return dict(r_,**(dict(turned='raise') if turned_ else {}),note=('מאז שהשורה נכתבה הפעולה הפכה להעלאת חשיפה, ולכן היא לא חלה מיד. ' if turned_ else '')+str(text_ or '')+' '+str(r_.get('note') or ''))
def modules_auto_he(b_):
    """what the loop and the authority still do by themselves on real money, by the switches of this account as they are now (never 'nothing' while one of them only records); the acts are named from
    the one table, proposals.AUTO"""
    return PRP.auto_he(b_._en('demote_by_owner'),b_._en('raise_by_owner'),b_._en('hv_move_cash'))
def modules_api(acct=None):
    """GET /api/modules (?acct=<account>): every module with where it is, its paper twin and how faithful it is (P0-C1), the P0-C2 card, what waits 24 hours, and the open proposals"""
    b_=ACCTS.get(str(acct or 'main')) or ACCTS.get('main') or LVB
    if b_ is None or not hasattr(b_,'modules_view'): return dict(ok=False,error='אין חשבון בכסף אמיתי')
    n_=b_.name; pr_=('module:','hv_release:','loop:','raise:','harvest_real:','authority:','sleeve:','ai_off','exec_wait:'); G_=[p_ for k_,p_ in (_gov_load().get('pending') or {}).items() if str(k_).startswith(pr_)]
    try: P_=PRP.build(proposals_facts(),PRP.load(PROPP)); pe_=None
    except Exception as e_: P_=[]; pe_=repr(e_)[:160]; log('proposals',traceback.format_exc()[-400:])
    return dict(ok=True,acct=n_,accts=[dict(name=k_,label=getattr(x_,'label',k_)) for k_,x_ in list(ACCTS.items())],modules=b_.modules_view(),twin=TWL.view(n_),proposals=P_,proposals_error=pe_,gov=dict(on=gov_delay_on(),delay_h=float(cfgv('governance','delay_h',24)),pending=G_),
                note='כל מסלול עובר בין כסף אמיתי לצל בלחיצה שלך. לצל: מיד. חזרה לכסף אמיתי: 24 שעות אחרי האישור, וניתן לביטול. '+modules_auto_he(b_))
# ---- V0.11 stage 2, batch S2F: the goal and expectation cards (goalcards.py) and the glide dial's deposit plan (D1.4)
def glide_store(v_,via='page'):
    """the plan is kept (state/glide.json, private: no export, log or public view carries the amount) with its approval record (T4, auditlog.approve_part: the hash
    of the plan, never the amount), and the main account gets it at once. A plan whose approval cannot be written is not kept: the file goes back to what it was.
    Every place that holds the amount, all of them on this computer only: 1. state/glide.json (this file); 2. config.json's monthly_deposit, when it was typed there;
    3. state/governance.json: the request of a higher plan, while it waits its 24 hours and after it, in 'done', the list of the last 50 requests that were applied,
    cancelled or refused (GET /api/governance answers the pages of this computer with the last ten); 4. state/live/state.json and its two copies (state.json.1, state.json.2):
    st['glide']['monthly_deposit'], the plan the last decision of the glide used, while enforce.glide is not off; 5. a backup to restore from (backups/, and upgrades/state_before_*.zip) holds these
    files as they are. Every export masks it in all of them. No message, log line, title, blocks row or override row holds it"""
    try: v_=round(float(v_),2)
    except (TypeError,ValueError): return dict(ok=False,code='bad_type',error='סכום לא תקין')
    if not 0<=v_<=1e6: return dict(ok=False,code='bad_value',error='סכום מחוץ לטווח (0 עד מיליון דולר בחודש)')
    p_=f'{HOME}/state/glide.json'; h_=glide_hash(v_)
    try: was_=open(p_,'rb').read() if os.path.exists(p_) else None
    except OSError: was_=None
    try: os.makedirs(f'{HOME}/state',exist_ok=True); wjson(p_,dict(monthly_deposit=v_,t=time.strftime('%Y-%m-%d %H:%M',time.gmtime())))
    except Exception as e_: return dict(ok=False,code='not_saved',error=f'התוכנית לא נשמרה ({type(e_).__name__})')
    try: r_=ALG.approve_part(HOME,'engine',eng_part(plan=h_),'glide_plan',route='engine',limits=dict(plan=h_),by='user',via=via)
    except Exception as e_: r_=dict(ok=False,error=type(e_).__name__)
    if not r_.get('ok'):
        try:
            if was_ is None: os.remove(p_)
            else: open(p_,'wb').write(was_)
        except OSError: pass
        return dict(ok=False,code='not_saved',error=f"התוכנית לא נשמרה: האישור שלה לא נרשם ({r_.get('error')})")
    b_=ACCTS.get('main') or LVB
    if b_ is not None: _glide_cfg(b_.cfg)
    return dict(ok=True)
def glide_set(b):
    """POST /api/glide/plan: the owner's monthly deposit plan, with a click. It changes an exposure only while enforce.glide is 'on': there a lower plan (a
    lower exposure) applies at once and takes back a raise that waits, and a higher one waits the 24-hour governance. The amount is in no message, log line, title or
    row of state/overrides.jsonl; the request itself holds it in state/governance.json, while it waits and afterwards in the list of the last 50 that were done (glide_store
    names every place that holds the amount; every export masks them all).
    S2F fix round: while the plan in force is not known (unreadable, or written by hand) any amount but 0, or but the plan approved last, may be a raise: it waits, and says so"""
    if not CNSN.ok('rules_edit',b.get('confirm')): return dict(ok=False,error=CNSN.err('rules_edit'),need_confirm=True)
    try: v_=float(b.get('monthly'))
    except (TypeError,ValueError): return dict(ok=False,code='bad_type',error='סכום לא תקין')
    if not 0<=v_<=1e6: return dict(ok=False,code='bad_value',error='סכום מחוץ לטווח (0 עד מיליון דולר בחודש)')
    v_=round(v_,2); s_=glide_plan_state(); cur_=s_['v']; up_=v_>0 and glide_hash(v_)!=glide_approved() if cur_ is None else v_>cur_+1e-9
    if EN('glide')=='on' and up_ and gov_delay_on():
        def ov_(p_):          # the newest number is the one that waits: a higher one starts its own 24 hours, a lower one keeps the clock of the one it replaces
            w_=float((p_.get('args') or {}).get('monthly_deposit') or 0); return 'same' if abs(w_-v_)<.005 else 'clock' if v_<w_ else 'new'
        r_=gov_request('glide:plan','חוגת הגלישה: תוכנית הפקדות גבוהה יותר (חשיפה גבוהה יותר)',dict(monthly_deposit=v_),over=ov_)
        if r_.get('pending') and cur_ is None: r_['note']=str(r_.get('note') or '')+' '+GLC.WAIT_UNKNOWN.format(why=str(GLC.STUCK.get(s_['why'],s_['why'])).split('. ')[0])
        _rules_log(dict(key='glide.plan',result='pending' if r_.get('ok') else 'refused',aggressive=True,at=r_.get('at'),error=r_.get('error'))); return r_
    r_=glide_store(v_)
    if r_.get('ok') and (_gov_load().get('pending') or {}).get('glide:plan'): gov_cancel('glide:plan','שמרת תוכנית הפקדות חדשה אחרי הבקשה'); r_['cancelled']=True          # the newest number is his last word
    _rules_log(dict(key='glide.plan',result='applied' if r_.get('ok') else 'refused',error=r_.get('error'))); return r_
def goal_own(b_):
    """the cards' own numbers, from the bot's own books. A number that is not there is None and the card says so; nothing is filled in from the research.
    S2F fix round (issue 1): every number that a new starting point begins again (return, holding, drawdown, days, gap) comes with that point's date, from one helper
    (livebot.perf_base); before a full day of data there is no number. The fees and this year's sales are of the whole journal and carry their own base"""
    o_={}; day_=lambda t_: time.strftime('%Y-%m-%d',time.gmtime(float(t_)))
    def n_():
        g_=TL.daily_from_csv(LOGNS,'v7ns'); s_=TL.series_stats(list(g_['v7ns'].values)) if g_ is not None and len(g_)>=2 else None
        return s_ and dict(max_dd_pct=s_['max_dd_pct'],ret_pct=s_['ret_pct'],days=(g_.index[-1]-g_.index[0]).days,since=str(g_.index[0])[:10])
    try: o_['v7ns']=cached('goal_v7ns',n_,600)
    except Exception: pass
    if b_ is None or not b_.st.get('started_at'): return o_
    st_=b_.status or {}; t_=((st_.get('stats') or {}).get('total')) or {}; px_=(b_.last_quote or {}).get('mid'); now_=float(b_.clock()); y_=time.strftime('%Y',time.gmtime(now_))
    base_,new_=b_.perf_base(); days_=(now_-base_)/86400; full_=days_>=1; gb_,dv_=b_.gap_view()          # (second fix round, S2F-r4: only the gap of the present point, livebot.gap_view)
    o_.update(since=day_(base_),new_point=new_,started=day_(b_.st['started_at']),days=days_ if full_ else None,equity=t_.get('equity'),fees_usd=t_.get('fees'),
              max_dd_pct=t_.get('max_dd_pct') if full_ else None,hold_pct=t_.get('hold_pct') if full_ else None,gap_since=gb_ and day_(gb_),divergence_pct=dv_ if gb_ and now_-gb_>=86400 else None)
    try: o_['twr_pct']=round((float(b_.perf_ratio(t_['equity']))-1)*100,2) if full_ else None
    except Exception: pass
    try: o_['min_usd']=float(b_.venue.limits().min_usd(px_))
    except Exception: pass
    o_['sells_year']=_by_mtime(f'sells:{y_}:{b_.name}',f'{b_.dir}/journal.csv',lambda p_: len({r_.get('cid') for r_ in CCH.read_journal(p_) if r_.get('kind')=='fill' and r_.get('mode')=='live' and r_.get('side')=='sell' and str(r_.get('t') or '').startswith(y_)}))
    o_['fees_since']=_by_mtime(f'first:{b_.name}',f'{b_.dir}/journal.csv',lambda p_: min((str(r_.get('t'))[:10] for r_ in CCH.read_journal(p_) if r_.get('kind') in ('fill','fee') and r_.get('mode')=='live' and r_.get('t')),default=None))
    return o_
def goalcards_view():
    """GET /api/goalcards: the six cards of the risk page (goalcards.build); display only, for the main account"""
    if not ES('goal_cards',True): return dict(ok=True,on=False,cards=[])
    b_=ACCTS.get('main') or LVB; s_=glide_plan_state()
    if b_ is not None: _glide_cfg(b_.cfg)          # (a plan changed by hand while the bot runs: the card and the executor see the same one)
    g_=b_.glide_view() if b_ is not None else dict(mode=EN('glide'),monthly=s_['v'],why=s_['why']); g_['plan_usd']=s_['found'] if s_['why']=='plan_unapproved' else None; w_=(_gov_load().get('pending') or {})
    g_['waiting']=[dict(kind=k_,he=p_.get('he'),at=p_.get('at_s')) for k_,p_ in w_.items() if k_=='glide:plan' or k_.endswith(':enforce.glide') or k_.endswith(':glide')]
    if b_ is not None: d_=b_.deposits_in(90.) if b_.st.get('started_at') else {}; g_.update(dep90_usd=d_.get('usd'),dep90_since=d_.get('since'),dep90_gaps=d_.get('gaps'))
    return dict(ok=True,on=True,cards=GLC.build(goal_own(b_),g_,tax_profile(),POL.TAX_TYPES),glide=g_,consent='rules_edit',
                note='מספר של המחקר: סימולציה של V7ns על העבר, בתוך המדגם. מספר שלך: מהספרים של הבוט. השניים לא מעורבבים, ואף החלטה או פקודה לא קוראת את הכרטיסים.')
def _gov_sleeve_apply(k_,p_):
    a_=p_.get('args') or {}; b_=ACCTS.get(str(a_.get('acct') or 'main'))
    if b_ is None: return dict(ok=False,code='no_account',error='החשבון כבר לא קיים בבוט')
    with getattr(b_,'lock',None) or _NoLock():
        if not gov_still(): return dict(GOV_GONE)          # V0.11 last checks (S2E-E1)
        return b_.restart_sleeve(str(a_.get('sleeve') or ''),via='governance')          # the owner's ticket was taken when he asked (sleeve_set)
def live_plan_one(LVB,m,pr,I_,F,px,bar,labt=None,extra=None):
    """Everything one executor needs, from the frozen code and the swing model; the executor decides nothing on its own."""
    st_=LVB.st; t0=st_.get('started_at'); cap=LVB.capital()        # 8.0: start value plus deposits minus withdrawals
    # 9.9.10: right after a start in a new folder the on-chain file is not collected / checked yet, and the core would be planned in
    # reduced mode for one day (target 0% instead of 50% on 2026-11-25 and 2026-12-01: everything sold, bought back the next day).
    # For up to 2 hours after the start the real account gets no V7 decision in that state; then it gets whatever there is.
    oc_=(pr.get('onchain') or {}); wait_oc=bool(ES('onchain_wait_start') and oc_.get('on') and oc_.get('source')=='frozen' and oc_.get('mode')=='reduced'
                                              and (oc_.get('need_check') or 'אין עדיין' in str(oc_.get('why') or '')) and time.time()-STARTED<7200)
    if wait_oc: extra=dict(extra or {},waiting='ממתין לנתוני ה-on-chain החיים (נאספים ונבדקים אחרי הפעלה בתיקייה חדשה, עד שעתיים); עד אז אין החלטה של V7 לכסף האמיתי')
    if st_.get('mode','off')=='off' or not t0 or not cap or wait_oc:
        env0_=env_plan(LVB,None,None,None,[],(extra or {}).get('parts'),px) if wait_oc else None      # V0.11 stage 2 (S2C, M9): no V7 decision, so no core target; the sleeves' approvals go on
        LVB.set_plan(dict(t=str(m.index[-1]),px=px,lab=labt,harvest=auth_harvest(x28_harvest(harvest_inputs(pr))),**(extra or {}),**({'envelope':env0_} if env0_ else {}))); return
    # like V7's own start (the day before launch): the frozen code then has the decision of the launch day and that day's range-buy window
    start=(pd.Timestamp(t0,unit='s',tz='UTC').floor('D')-pd.Timedelta(days=1)).strftime('%Y-%m-%d'); r=decide_rt(m,pr,I_,F,start,float(cap),bot=LVB)
    o=r['order']; D=r['days']; tv=W7.value_now(r,px); tg_=None; dday=None
    if len(D): tg_=D.target.dropna(); dday=str(tg_.index[-1].date()) if len(tg_) else None; tg_=float(tg_.iloc[-1]) if len(tg_) else None
    hold_=None; tg_raw_=tg_; pp_=dict((extra or {}).get('parts') or {})      # V0.11: this account's own copy of the plan's parts (the bar's dict is shared)
    if ES('onchain_hold') and oc_.get('on'):              # V0.06: stale on-chain data never moves real money (25.11 and 1.12: sold everything, bought back next day)
        if ES('onchain_hold_failsafe',True):
            # V0.11 (S0-14): oc_hold no longer raises on a write; any other error keeps the stored full-data target (memory) or no target at
            # all (the core keeps its target and its BTC), never the reduced one, with a money-path alert
            try: tg_,hold_=oc_hold(LVB.name,oc_,tg_,dday,kept_day=(st_.get('core') or {}).get('day'))
            except Exception:
                tb_=traceback.format_exc(); log('onchain hold',tb_[-300:])
                if oc_.get('mode')!='full':
                    try:      # B5 fix round: the copy in memory is checked too (an entry of the wrong shape raised here again: no plan for the account)
                        a_=(_och_entry(OCHM['H'].get(LVB.name)) if isinstance(OCHM.get('H'),dict) else None) or {}
                        tg_=float(a_['target']) if a_.get('target') is not None and (time.time()-float(a_.get('t') or 0))/86400.<=float(cfgv('data','onchain_hold_days',3)) else None
                    except Exception: tg_=None
                    hold_=dict(held=True,target=tg_,reduced_target=tg_raw_,error=True,why='ההחזקה של היעד נכשלה: '+tb_.strip().splitlines()[-1][:120])
                else: hold_=dict(error=True,why='ההחזקה של היעד נכשלה: '+tb_.strip().splitlines()[-1][:120])
                tb_h_=tb_
            else: tb_h_=str((hold_ or {}).get('why') or '')
            if hold_ and hold_.get('error') and not hold_.get('released'):
                stage_fail('onchain_hold',tb_h_ or 'onchain hold',money=True,he='ההחזקה של יעד הליבה בתקלת on-chain לא נקראה: הליבה שומרת את היעד שלה' if tg_ is None else 'ההחזקה של יעד הליבה נכשלה: מוחזק היעד האחרון מנתונים מלאים')
            pp_['hold']='ok' if not hold_ else ('error' if hold_.get('error') else ('held' if hold_.get('held') else 'released'))
        else:
            try: tg_,hold_=oc_hold_v006(LVB.name,oc_,tg_,dday)
            except Exception: log('onchain hold',traceback.format_exc()[-300:])
    hold_err_=bool(hold_ and hold_.get('error') and tg_ is None)     # V0.11 (S0-14): no V7 target for real money this bar (the core keeps its own)
    try:
        dd_=pr['d'].close; ok_=(dd_.index+pd.Timedelta(days=1))<=pd.Timestamp.now(tz='UTC'); rv_=float(np.log(dd_[ok_]).diff().rolling(20,min_periods=15).std().iloc[-1]*np.sqrt(365))
        cons_=round(min(1.,.40/rv_),2) if rv_>0 else 1.
    except Exception: cons_=1.
    twin=dict(value=tv,capital=float(cap),start=start,core_target=tg_,v7_target=tg_ if not hold_err_ else tg_raw_,decision_day=dday,v7_day=dday,gate=r.get('gate'),cons_scale=cons_,basis=OCK.get('basis'),onchain_hold=hold_,
              bid=dict(state=o['state'],level=o['level'],notional=o['notional'],placed=o['placed_or_filled'],hold_days=(o.get('setting') or {}).get('hold_days'),vol_ratio=o.get('vol_ratio'),vol_needed=o.get('vol_needed'),qty=o.get('qty'),entry=o.get('entry')),
              cash=r['cash'],btc=r['btc']+r['bid_btc'],actions=[{'t':str(x.time)[:16],'track':x.track,'side':x.side,'price':round(x.price,2),'usd':round(x.usd,2)} for x in r['L'].tail(12).itertuples()][::-1])
    if LVB.name=='main':
        try:
            if ai_authority_end(None if hold_err_ else tg_):     # 9.9.2: authority ends when the verdict changes (V0.11 stage 2, S2E fix round: by the owner's two switches)
                tg('מוח AI: הסמכות על הכסף האמיתי בוטלה אוטומטית, כי פסק הדין של המעגל הסגור השתנה. '+lead_after('ai',None if hold_err_ else tg_)['he']+' מחליט.'); log('ai authority revoked by the loop verdict')
        except Exception: log('ai authority check',traceback.format_exc()[-300:])
    rt_=AIB.real_target(base=tg_) if LVB.name=='main' and not hold_err_ else None
    ch_=None; on_=None; kept_=hold_kept(st_) if hold_err_ and LVB.name=='main' else None
    if kept_ is not None:          # B5 fix round (S0-14): with no V7 target this bar, a lower target of the AI brain or the champion still goes through
        try: rt_=hold_ai_down(kept_)
        except Exception: log('ai hold down',traceback.format_exc()[-300:]); rt_=None
    if not rt_ and LVB.name=='main' and not hold_err_:    # V0.02: the champion of the loop drives the core, under the authority the user turned on
        try: ch_=AUTH.champion_target(tg_,loop_exposure)
        except Exception: log('champion',traceback.format_exc()[-300:])
    elif not rt_ and kept_ is not None:
        try: ch_=hold_champion_down(kept_)
        except Exception: log('champion hold down',traceback.format_exc()[-300:])
    le_=rt_ if (rt_ or {}).get('ended') else ch_ if not rt_ and (ch_ or {}).get('ended') else None
    if le_:                                               # V0.11 stage 2 (S2E second fix round, S2E-R1): a lead that ended: the lower of V7's target and the level it held (authority.lead_end)
        twin.update(core_target=le_['target'],decision_day=AUT.lead_day(le_['end'],dday,le_['target']),lead_end=dict(by='ai' if rt_ else 'champion',level=le_.get('level'),v7=tg_))
    elif rt_: twin.update(core_target=rt_['target'],decision_day=rt_['decision'],ai=True,ai_raw=rt_.get('raw'),ai_clamped=rt_.get('clamped'))
    elif ch_: twin.update(core_target=ch_['target'],champion=ch_)
    elif LVB.name=='main':                                # 9.9.16: the one decision on real money (not together with the AI brain's authority; V0.11: with no V7 target, hold_err_, one_route gives none)
        try:
            on_=one_route(tg_)
            if on_: twin.update(core_target=on_['target'],one=on_)
        except Exception: log('one route',traceback.format_exc()[-300:])
    elif LVB.name=='main' and AIB.st['authority'].get('on'): twin.update(ai_off_why=AIB.st.get('rt_why'))
    # V0.11 stage 2 (S2C, M9): the envelope, after the start wait, the on-chain hold and the override. The V7ns target it takes is tg_ (after oc_hold);
    # in a bar with no V7 target (hold_err_) there is none, and none is sent
    ex_=exp_plan(LVB,pr,dday)                             # the experiment's own target, a proposal like the others (V0.11 S2C fix round: it did not pass the envelope)
    env_=env_plan(LVB,twin,None if hold_err_ else tg_,dday,env_props(rt_,ch_,on_),pp_,px,hold_,exp_=ex_,cap_=lead_cap(rt_,ch_))
    if ex_ and ex_.get('error') and not ex_.get('refused'): ex_=None          # V0.11 S2C second fix round: the rule failed and the envelope only records: the plan is the one of before (no experiment in it, the core keeps its last)
    sw=None
    try:
        row=next((x for x in ((S.get('swing') or {}).get('rows') or []) if x.get('setup')==SWG.SEL['setup']),None)
        if row and row.get('p_now') is not None: sw=dict(p=float(row['p_now'])/100,at=row.get('at'),theta=float(SWG.SEL['theta']))
    except Exception: pass
    sw=x28_swing(sw)                                      # 9.9.24: the measured target, stop and holding time beside the fixed ones (a paper twin; real money only after the user's click)
    # the short window and its two paper twins (margin, Broker CFD) with their published costs, refreshed hourly
    tgs_=margin_day_lock(dday,tg_,'short:'+str(LVB.name))      # 9.9.5: the short advice holds the decision day's window too, like the margin account
    sh=dict(window=bool(tgs_ is not None and tgs_<=.25),core_target=tgs_)
    RX=RTX.setdefault('acct',{}).setdefault(LVB.name,{'short':None,'short_t':0}) if LVB.name!='main' else RTX
    if RX['short'] is None or time.time()-RX['short_t']>3600 or RX.get('short_start')!=start:
        if ES('short_twins_job',True):
            # V0.11 F3 (FB-12): two more full runs of the twin, for paper values only (the page): after this bar's plans are delivered
            # (short_twins_run, the same thread); this plan shows the last ones. Off: here, inside the money step (stage 0)
            SHQ[LVB.name]=(LVB,m,pr,I_,F,start,float(cap),RX); RX.update(short_t=time.time(),short_start=start); RX['short']=RX['short'] or {}
        else: short_twins(LVB,m,pr,I_,F,start,float(cap),RX)
    sh['paper']={k_:round(W7.value_now(v_,px),2) for k_,v_ in (RX['short'] or {}).items()}
    dec=RTX.get('decline')
    if not dec or RTX.get('decline_day')!=pr['day']:
        try:
            b5=I_['b5']; dd=b5.resample('1D').agg({'close':'last','low':'min'}).dropna(); dd=dd[dd.index+pd.Timedelta(days=1)<=b5.index[-1]]; dec=DC.plan(dd); RTX.update(decline=dec,decline_day=pr['day'])
        except Exception: log('decline plan',traceback.format_exc()[-300:])
    al_=None
    try:
        al_=ALLOC.plan_for(LVB,px,(extra or {}).get('cycle_id'),plan=dict(twin=twin,lab=labt,experiment=ex_))     # 9.9.3 batch C5: the sleeve caps (shadow unless allocator.enforce)
        pp_['alloc']='off' if al_ is None else ('ok' if al_.get('enforce') else 'shadow')
    except Exception:
        tb_=traceback.format_exc(); log('allocator',LVB.name,tb_[-300:]); pp_['alloc']='failed'
        if ES('failclosed_parts',True) and bool((getattr(ALLOC,'cfg',None) or {}).get('enforce')):
            # V0.11 (S0-15): an enforced allocator that failed caps the sleeves other than the core at 0 (the core stays uncapped, as V7); V0.10
            # left the caps out, so every sleeve bought without them
            al_=dict(v=1,enforce=True,failed=True,caps_usd={s_:0. for s_ in X28_SLV},why='המקצה נכשל בנר הזה: '+tb_.strip().splitlines()[-1][:120])
            stage_fail('alloc',tb_,money=True,he='המקצה (שנאכף) נכשל בנר הזה: אין קניות חדשות במסלולים שאינם הליבה')
    if pp_ or isinstance((extra or {}).get('parts'),dict): pp_['as_of']=pp_.get('as_of') or round(time.time()); extra=dict(extra or {},parts=pp_)
    LVB.set_plan(dict(t=str(m.index[-1]),px=px,twin=twin,swing=sw,short=sh,decline=dec,lab=labt,harvest=auth_harvest(x28_harvest(harvest_inputs(pr))),experiment=ex_,**(extra or {}),**({'alloc':al_} if al_ else {}),**({'envelope':env_} if env_ else {})))
    if HTW.get(LVB.name)!=str(m.index[-1]):      # V0.08: the same bar is written once (a second plan of one bar duplicated its row, and a later reindex failed)
        HTW[LVB.name]=str(m.index[-1])
        pd.DataFrame([{'t':str(m.index[-1]),'twin':tv,'real':(LVB.status or {}).get('equity'),'px':px}]).to_csv(f'{LVB.dir}/history_twin.csv',mode='a',header=not os.path.exists(f'{LVB.dir}/history_twin.csv'),index=False)
HTW={}
SHQ={}
def short_twins(LVB,m,pr,I_,F,start,cap,RX):
    """the short window's two paper twins (Broker CFD and margin), each a full run of the real-money twin with a 50% short (paper values)"""
    c_=LVB.cfg['short']; out={}
    for k_,roll,pc in (('broker',float(c_.get('broker_rollover_day_pct',.06))/100,.001),('margin',float(c_.get('margin_rollover_day_pct',.12))/100,.004)):
        try: rs=decide_rt(m,pr,I_,F,start,float(cap),short=.5,roll=roll,pcost=pc,bot=LVB); out[k_]=rs
        except Exception: log('short twin',traceback.format_exc()[-300:])
    RX.update(short=out,short_t=time.time(),short_start=start)
def short_twins_run():
    """V0.11 F3 (FB-12): the short twins queued by this bar's plans, after money_path_done, in the bar's own thread (no file of the twin is
    written by two threads)"""
    while SHQ:
        n_,a_=SHQ.popitem()
        try: short_twins(*a_)
        except Exception: log('short twins',n_,traceback.format_exc()[-300:])
def s1_start():
    if os.path.exists(S1F): return open(S1F).read().strip()
    t=pd.Timestamp.now(tz='UTC').floor('5min').strftime('%Y-%m-%d %H:%M'); open(S1F,'w').write(t); return t
def swing_job(I_,px):
    """Every 4 hours: chance of every short-swing setup now, the walk-forward record, and the paper account of the method that passed."""
    if not SWL.acquire(blocking=False): return
    try:
        st=s1_start(); o=SWG.live(I_['b5'],W7.load_funding(collected=FUNDX),V.confirm(I_['E0'],5),st); lv=o.get('live') or {}
        rows=[]; v=1000.; P_=SWG.PREREG
        for x in lv.get('closed',[]):
            q=v/x['entry']; g_=x['net_pct']/100+2*(P_['fee']+P_['slip']); rows.append(dict(time=x['t'],track='SWING',side='BUY',price=x['entry'],btc=q,maker=False,usd=v))
            v*=1+x['net_pct']/100; rows.append(dict(time=x['exit'],track='SWING',side='SELL',price=x['entry']*(1+g_),btc=q,maker=True,usd=v))
        op=lv.get('open'); btc=0.; cash=v
        if op: btc=v/op['entry']; cash=0.; rows.append(dict(time=op['t'],track='SWING',side='BUY',price=op['entry'],btc=btc,maker=False,usd=v))
        Ln=pd.DataFrame(rows,columns=['time','track','side','price','btc','maker','usd']); ch=None
        if os.path.exists(LEDS1):
            Lo=pd.read_csv(LEDS1); k_=min(len(Lo),len(Ln)); Lc=Lo.iloc[:max(0,k_-1)]
            ch=int(((Lc.time.astype(str).values!=Ln.time.astype(str).values[:len(Lc)])|(np.abs(Lc.price.values-Ln.price.values[:len(Lc)])>1e-6)).sum()) if len(Lc) else 0
        Ln.to_csv(LEDS1+'.tmp',index=False); os.replace(LEDS1+'.tmp',LEDS1)
        b5=I_['b5']; i0=b5.index.searchsorted(pd.Timestamp(st,tz='UTC')); p0=float(b5.close.iloc[min(i0,len(b5)-1)])
        a=dict(cash=cash,btc=btc,short_btc=0.,short_entry=None,baseline=dict(value=1000.,price=p0,time=st),integrity=ch,open=op,closed=len(lv.get('closed',[])))
        set_(swing=o,s1=a); pd.DataFrame([{'t':str(b5.index[-1]),'s1':cash+btc*px,'hold':1000.*px/p0,'px':px}]).to_csv(LOGS1,mode='a',header=not os.path.exists(LOGS1),index=False)
        if ch not in (None,0) and not oc_expected('s1'): set_(error='החלטות קודמות של חשבון התנודות השתנו')
        oc_consume('s1')        # 9.9.5: the swing account uses the confirmed core as a feature, so an on-chain change on purpose is expected here too
        if op and S.get('_s1_open')!=op['t']:
            set_(_s1_open=op['t']); tg(f"תנודות (נייר): נכנס לקנייה ב-{op['entry']:,.0f}$, יעד {op['tp']:,.0f}$, עצירה {op['sl']:,.0f}$, עד {op['until']} UTC. סיכוי לפי המודל {op['p']}%.")
        PANEL_ERR.pop('swing',None)
    except Exception as e_:
        log('swing',traceback.format_exc()[-500:])
        if ES('panels_truth',True): PANEL_ERR['swing']=dict(t=time.strftime('%Y-%m-%d %H:%M'),cause=HLT.Heavy.cause(e_),error=f'{type(e_).__name__}: {str(e_)[:120]}')     # V0.11 stage 1 (FB-9)
    finally: SWL.release()
CTRL={'v7n':('V7 בלי ריבית',dict(no_rf=True)),'v7ns':('V7 בלי ריבית ובלי שורט (המדד הספוטי)',dict(no_rf=True,short=0.)),'v7q':('V7 ספוטי עם קניית טווח ברבע גודל (מבחן 4 של V0.06)',dict(no_rf=True,short=0.,share=.25)),'v7z':('V7 ספוטי בלי קניית טווח (מבחן 4 של V0.06)',dict(no_rf=True,short=0.,share=0.)),'v7s':('ליבה + שורט (בלי קניית טווח)',dict(share=0.)),'v6c':('ליבה + ריבית (בלי קניית טווח ובלי שורט)',dict(share=0.,short=0.))}
def ctrl_step(key,r,px,bar_t,run):
    # control accounts for attribution: same frozen V7 code with one part switched off; their own ledger, baseline and integrity check
    led=f'{HOME}/state/ledger_{key}.csv'; bf=f'{HOME}/state/baseline_{key}.json'; L_=r['L']; ch=None
    if os.path.exists(led):
        p_=pd.read_csv(led,parse_dates=['time']).sort_values(['time','track','side','price','btc'],kind='mergesort').reset_index(drop=True)
        if ledger_prev(key,led,p_,(run or {}).get('v7_start')) is not None: ch=ledger_changed(key,p_,L_,'rel')      # V0.11 stage 1 (FB-2): read from disk every run
    L_.to_csv(led+'.tmp',index=False); os.replace(led+'.tmp',led); ledger_stamp(led,(run or {}).get('v7_start'),len(L_)); v=W7.value_now(r,px)
    base=json.load(open(bf,encoding='utf-8')) if os.path.exists(bf) else None
    if base is None: base={'time':bar_t,'price':px,'value':v}; wjson(bf,base)
    HE7={**HE,'SHORT':'שורט'}
    return dict(cash=r['cash'],btc=r['btc']+r['bid_btc'],short_btc=r['short_btc'],short_entry=r['short_entry'],actions=[{'t':str(x.time)[:16],'track':HE7[x.track],'side':HE7[x.side],'price':round(x.price,2),'usd':round(x.usd,2)} for x in L_.tail(30).itertuples()][::-1],target=None,integrity=ch,baseline=base,n=len(L_),interest=r['interest'],funding=r['funding_total'])
def decide_v4(m,pr,start,I_=None,F=None):
    # the same call as the frozen V4 command line; 9.9.2: F (= W4.forecast(b5,'1d'), what simulate computes when F is None) is passed
    # in when the bar already made it, so it is computed once a bar instead of twice
    return W4.simulate(I_ if I_ is not None else light_I(m,pr),start=start,capital=PARAM['capital'],F=F)
def book(led):
    c=PARAM['capital'];core=0.;lots=0.
    for x in led.itertuples():
        k=PARAM['fee']+PARAM['slip'] if x.track=='GAL' else PARAM['fee']
        if x.side=='BUY': c-=x.usd*(1+k)
        else: c+=x.usd*(1-k)
        if x.track=='GAL': core+=x.btc if x.side=='BUY' else -x.btc
        else: lots+=x.btc if x.side=='BUY' else -x.btc
    return c,core,lots
HE={'GAL':'גל','HARVEST':'קציר','BUY':'קנייה','SELL':'מכירה','CORE':'ליבה','BID':'קניית טווח'}
LK=threading.Lock()
def apply_learned(o):
    set_(market=o.get('market'),forecast=o.get('forecast'),forecast_onchain=o.get('onchain'),skill=o.get('forecast_skill_history'),analogs=o.get('analogs'),live_score=o.get('live_forecast_score'),challenger={**(o.get('challenger') or {}),'params':o.get('challenger_params')},review=o.get('challenger_review'))
def load_learned():
    f=f'{HOME}/learn/latest.json'
    if os.path.exists(f):
        try: o=json.load(open(f,encoding='utf-8')); apply_learned(o); return o
        except Exception: return None
LREC={}
def learning_record(now=None):
    """V0.11 stage 1 (FB-7, engine_safety.learning_one_record): the one record of the daily learning layer that the system block (/api/system)
    and the self-check both read. Stage 0 kept two: the system block showed S['learning_status'], which only a run in THIS process sets (after a
    restart it was empty: "has not run" while learn/latest.json from an earlier run was loaded), and the self-check said "ran" whenever a market
    state was loaded. Here: a failure in this process first; otherwise learn/latest.json (its time and the day it closes) is the run, whoever made
    it; otherwise it has not run. ok: True ran within 2 days, False failed or older, None not yet."""
    now=time.time() if now is None else now; st_=str(S.get('learning_status') or '')
    if st_.startswith('נכשלה'): return dict(ok=False,text=st_,at=None,asof=None,src='failed')
    f_=f'{HOME}/learn/latest.json'
    try: mt_=os.path.getmtime(f_)
    except OSError: mt_=None
    if mt_ is None:
        if st_: return dict(ok=True,text=st_,at=None,asof=None,src='status')
        return dict(ok=None,text='עדיין לא רצה: רצה פעם ביום אחרי סגירת היום (00:00 UTC), בפעם הראשונה בשעות הקרובות',at=None,asof=None,src='never')
    if LREC.get('mt')!=mt_:
        asof_=None
        try:
            with open(f_,encoding='utf-8') as fh_: asof_=json.load(fh_).get('asof_close')
        except Exception: asof_=None
        LREC.update(mt=mt_,asof=asof_)
    at_=dt.datetime.fromtimestamp(mt_).strftime('%Y-%m-%d %H:%M'); age_d=(now-mt_)/86400.; asof_=LREC.get('asof')
    if age_d>2: return dict(ok=False,text=f'רצה לאחרונה ב-{at_} (לפני {age_d:.0f} ימים; נתוני הסגירה עד {asof_ or "—"}); היא אמורה לרוץ פעם ביום',at=at_,asof=asof_,src='file')
    how_='' if st_.startswith('רצה בהצלחה') else ' (נטען מהקובץ אחרי ההפעלה)'
    return dict(ok=True,text=f'רצה בהצלחה ב-{at_} (נתוני הסגירה עד {asof_ or "—"}){how_}',at=at_,asof=asof_,src='file')
def run_learner(today):
    if not LK.acquire(blocking=False): return
    try:
        o=load_learned(); want=(pd.Timestamp(today)-pd.Timedelta(days=1)).strftime('%Y-%m-%d')
        if o and o.get('asof_close')==want: return
        log('learning layer started')
        with LOT: rows=sorted(live.values())
        u=sorted(f for f in os.listdir(f'{HOME}/data/updates') if 'latest' in f)[-1]; p=f'{HOME}/data/updates/{u}'; base=pd.read_csv(p); 
        if rows:
            a=pd.DataFrame(rows,columns=['timestamp','open','high','low','close','volume']); base=pd.concat([base[base.timestamp<a.timestamp.iloc[0]],a]); tmp=p+'.tmp'; base.to_csv(tmp,index=False); os.replace(tmp,p)
        cfg=json.load(open(RUN,encoding='utf-8')); 
        with open(f'{HOME}/frozen_config.json','w',encoding='utf-8') as f: json.dump({**PARAM,'start':cfg['start']},f)
        env=HLT.child_env({**os.environ,'BOT_HOME':HOME,'PYTHONUTF8':'1'}); r=TL.run([sys.executable,'-X','utf8','-I',f'{HOME}/app/learner.py'],capture_output=True,text=True,env=env,encoding='utf-8',errors='replace')
        if r.returncode:
            last_=(r.stderr.strip().splitlines() or ['?'])[-1][:160]
            # 8.0: the cause in words (7.9 showed only "failed"); a memory failure is raised so the job gate tries again when memory is free
            cause_=HLT.Heavy.cause(MemoryError(last_)) if ('MemoryError' in r.stderr or 'Unable to allocate' in r.stderr) else HLT.Heavy.cause(RuntimeError(last_))
            log('learner error',r.stderr[-400:]); set_(error=f'השכבה הלומדת נכשלה: {cause_}',learning_status=f'נכשלה ב-{dt.datetime.now().strftime("%Y-%m-%d %H:%M")}: {cause_} · {last_}')
            if 'זיכרון' in cause_: raise MemoryError(last_)
            return
        o=json.loads(r.stdout.strip().splitlines()[-1]); apply_learned(o); log('learning layer finished'); set_(learning_status=f"רצה בהצלחה ב-{dt.datetime.now().strftime('%Y-%m-%d %H:%M')}")
        if str(S.get('error') or '').startswith('השכבה הלומדת נכשלה'): set_(error=None)
        tg('דוח יומי: '+daily_text())
    except MemoryError: raise
    except Exception as e: log('learner',traceback.format_exc()[-400:]); set_(error=f'שכבה לומדת: {HLT.Heavy.cause(e)}')
    finally: LK.release()
def daily_text():
    s=snapshot(); a=s.get('v7') or {}; aw=s.get('aware') or {}
    if a.get('value') is None: return f"מצב שוק: {(s.get('market') or {}).get('regime','')}"
    return f"V7: {a['value']:.2f}$ מול קנה והחזק {a['hold']:.2f}$ | חשיפה {a['exposure']:.1f}% | {(aw.get('phase') or '')} | מצב שוק: {(s.get('market') or {}).get('regime','')}"
def init_aware(m0):
    try:
        now=int(time.time()); m=merged(m0,now-now%60).iloc[-90*1440:]; ts=((m.index-pd.Timestamp(0,tz='UTC'))//pd.Timedelta(seconds=1)).values.astype('int64')
        A.seed(ts[-46080:],m.close.values[-46080:],m.volume.values[-46080:]); log('awareness seeded'); A.pretrain(ts,m.close.values,m.volume.values); log('awareness pretrained')
    except Exception: log('awareness init',traceback.format_exc()[-500:])
def aware_loop():
    n=0
    while True:
        t0=time.time()
        try:
            A.tick(t0)
            if C[0] is not None: A.ext=C[0].live
        except Exception:
            n+=1
            if n%60==1: log('awareness tick',traceback.format_exc()[-500:])
        time.sleep(max(.05,1-time.time()%1))
# ---------- main loop ----------
def complete_days(pr,I_):
    # the last daily row is the day now running; forecasts are made from the last finished day only
    d=pr['d']; return d[d.index+pd.Timedelta(days=1)<=I_['b5'].index[-1]]
def oos_age_days():
    """How old the learning layer's last output is (learn/oos.pkl), in days; None when there is none."""
    try: return round((time.time()-os.path.getmtime(f'{HOME}/learn/oos.pkl'))/86400,2)
    except OSError: return None
def combined_refresh():
    """9.9.15: the combined direction forecast again, right after the learning layer finished. The daily forecast job runs when the day
    opens, before the learner of that day, so until 9.9.14 the combined forecast always read yesterday's learner output (a day late)."""
    pr=CUR.get('pr'); I_=CUR.get('I'); old=S.get('combined') or {}
    if pr is None or I_ is None or not os.path.exists(f'{HOME}/learn/oos.pkl'): return None
    dc=complete_days(pr,I_); day=str(dc.index[-1].date()); st=AIO.load_pickle_safe(f'{HOME}/learn/oos.pkl',dict,log)      # V0.08: an unreadable cache is set aside, not a failure
    if not st.get('oos'): return None
    comb=SCR.combined(dc.close,st.get('oos') or {},V.confirm(I_['E0'],5))
    set_(combined=dict(old,day=day,rows=comb,refreshed=time.strftime('%Y-%m-%d %H:%M',time.gmtime()),oos_age_days=oos_age_days())); CNB['t']=0; log('combined forecast refreshed after the learner',day); return comb
def learner_then_combined(day):
    r_=run_learner(day)
    try:
        if ES('combined_after_learner'): combined_refresh()
    except Exception: log('combined refresh',traceback.format_exc()[-300:])
    return r_
def daily_expect(m,pr,I_,F,days7):
    """Once a day, away from the decision loop: combined direction forecast, the account's expected range, and grading of every past forecast."""
    dc=complete_days(pr,I_); day=str(dc.index[-1].date()); cl=dc.close
    va=days7.value[days7.index.isin(dc.index)]; comb=None; cal=cal30=None
    try:
        st=AIO.load_pickle_safe(f'{HOME}/learn/oos.pkl',lambda: {'oos':{}},log)     # V0.08: an unreadable cache (another scikit-learn) is set aside and rebuilt
        comb=SCR.combined(cl,st.get('oos') or {},V.confirm(I_['E0'],5)); set_(combined=dict(day=day,rows=comb,note='שילוב של שש תחזיות. המשקל של כל אחת עולה כשהיא צדקה לאחרונה ויורד כשטעתה (ניקוד לוגריתמי, רק על תוצאות שכבר ידועות). הציון הוא מול שיעור הבסיס על 365 הימים האחרונים.'))
        PLG.add(HOME,PLG.dir_rows(day,float(cl.iloc[-1]),comb))
        try:                                                # 9.3: the correction that passed R41 (C2), graded live beside the raw forecast
            shr=ERR.shrink_1d(cl,st.get('oos') or {},V.confirm(I_['E0'],5),research_passed=REG.passed('R41')); set_(shrink1d=shr); PLG.add(HOME,PLG.dir_c2_rows(day,float(cl.iloc[-1]),shr))
        except Exception: log('error engine: day forecast',traceback.format_exc()[-300:])
        try: set_(bands=SCR.band_scale(cl,st.get('oos') or {}))
        except Exception: log('bands',traceback.format_exc()[-300:])
    except Exception: log('combined forecast',traceback.format_exc()[-400:])
    try:
        rh=decide_v7(m,pr,'2016-01-01',I_,F,hist=True); Dh=rh['days']; Dh=Dh[Dh.index.isin(dc.index)]; c_=cl.reindex(Dh.index); hold=1000*c_/c_.iloc[0]
        R99['v7_hist']=Dh.value.astype(float).copy()                                # 9.9: V7 over the whole history (from 2016), for the factory's report against V7
        cal=EX.calibration(Dh.value,hold,Dh.exposure); cal30=EX.calibration(Dh.value,hold,Dh.exposure,H=30,step=31); xp=Dh.exposure.copy()
        if len(days7) and pd.notna(days7.exposure.iloc[-1]): xp.iloc[-1]=float(days7.exposure.iloc[-1])   # today's real exposure of the live account
        al={h:c_['alpha_now'] for h,c_ in ((90,cal),(30,cal30)) if c_} or None
        mc22=EX.montecarlo(Dh.value,hold,xp,since='2022-01-01',alpha=al); mc16=EX.montecarlo(Dh.value,hold,xp,alpha=al)
        K_=('h','step','n','coverage','coverage_c','target','se','above_mid','alpha_now','verdict','verdict_c','beat_brier','beat_brier_base','note')
        cs=None if not cal else {k:cal[k] for k in K_}; cs30=None if not cal30 else {k:cal30[k] for k in K_}
        set_(expect_live=dict(day=day,value=float(va.iloc[-1]) if len(va) else None,mc22=mc22,mc16=mc16,calibration=cs,calibration30=cs30))
        if len(va): PLG.add(HOME,PLG.mc_rows(day,float(va.iloc[-1]),mc22))
    except Exception: log('expectations',traceback.format_exc()[-400:])
    try:
        # walk-forward record on all history, so every verdict exists from the first day instead of after months of live forecasts
        F4_=W4.forecast(I_['b5'].iloc[-5*365*288:],'4h'); rr=[SCR.range_record(F,'1d'),SCR.range_record(F4_,'4h')]
        try: CTX4H[0]=SCR.ctx_levels(F4_,'4h')
        except Exception: log('context levels',traceback.format_exc()[-300:])
        PLG.history(HOME,comb,rr,{30:cal30,90:cal})
    except Exception: log('prediction history',traceback.format_exc()[-400:])
    try: set_(tests_hist=dict(micro=LB.micro_hist(HOME),dvol=LB.dvol_test(HOME,cl),t=time.strftime('%Y-%m-%d %H:%M')))
    except Exception: log('history tests',traceback.format_exc()[-400:])
    try: PLG.grade(HOME,I_['b5'],cl,va); set_(predictions=PLG.summary(HOME))
    except Exception: log('prediction grading',traceback.format_exc()[-400:])
    errors_job(cl,I_)
    rc99_pre(cl,days7,m,dc)
    portfolio_job(cl,days7,m)
    rc99_daily(cl,days7,m,dc)
# ---------------- 9.9: the boards, built (factory, ranges, targets, playbook, stress, learning, cause chain, execution, scanner, readiness)
R99={'t':{}}; R99L=threading.Lock()
def fac():
    if R99.get('fac') is None: R99['fac']=FAC.Factory(HOME)
    return R99['fac']
def rgm():
    if R99.get('rgm') is None: R99['rgm']=RGM.Ranges(HOME)
    return R99['rgm']
def pln():
    if R99.get('pln') is None: R99['pln']=TGT.Planner(HOME)
    return R99['pln']
def lrn():
    if R99.get('lrn') is None: R99['lrn']=LRN.Learning(HOME)
    return R99['lrn']
def hzm():
    if R99.get('hzm') is None: R99['hzm']=HZM.Horizons(HOME)
    return R99['hzm']
# ---- 9.9.4: every horizon from a minute to two years (allhz.py); display, brain context and a forward record, no money
def ahz():
    if R99.get('ahz') is None:
        import allhz as AHM
        R99['ahz']=AHM.AllHz(HOME,fee=harvest_fee())
    return R99['ahz']
def ahz_days():
    """The complete UTC days. 9.9.5 (engine_safety.days_close_fix): pr['d'] is from the last prep, whose last row was the day in progress then;
    between midnight and the next prep that row looked complete with the close of 00:05. Now a day counts only once the minutes reach its
    end, and the last two rows take their close, high, low and volume from the minutes themselves."""
    pr=CUR.get('pr')
    if pr is None: return None
    d=pr['d']; m=CUR.get('m')
    if m is None or not len(m) or not ES('days_close_fix'): return d[(d.index+pd.Timedelta(days=1))<=pd.Timestamp.now(tz='UTC')]
    lastm=m.index[-1]; d=d[(d.index+pd.Timedelta(days=1))<=lastm]
    if not len(d): return d
    d=d.copy(); one=pd.Timedelta(days=1)
    for i_ in range(max(0,len(d)-2),len(d)):
        a_=int(m.index.searchsorted(d.index[i_],side='right')); b_=int(m.index.searchsorted(d.index[i_]+one,side='right'))
        if b_<=a_: continue
        w_=m.iloc[a_:b_]
        for c_,v_ in (('close',float(w_.close.iloc[-1])),('high',float(w_.high.max())),('low',float(w_.low.min())),('volume',float(w_.volume.sum()) if 'volume' in w_ else None)):
            if c_ in d.columns and v_ is not None: d.iloc[i_,d.columns.get_loc(c_)]=v_
    return d
def ahz_build_job():
    m=CUR.get('m'); I_=CUR.get('I') or {}
    if m is None or not len(m) or I_.get('b5') is None: raise RuntimeError('הנתונים עוד נטענים')
    a_=ahz(); a_.fee=harvest_fee(); r_=a_.build(m,I_['b5'],ahz_days()); log('all horizons built',r_); return r_      # 9.9.4: all of the history (columns read without a copy)
def ahz_view():
    def build():
        m=CUR.get('m'); I_=CUR.get('I') or {}; px=S.get('price')
        if m is None or not len(m) or not px: return dict(ok=False,why='הנתונים עוד נטענים')
        v_=ahz().now(float(px),m[['high','low','close']].iloc[-5000:],I_.get('b5'),ahz_days())
        if isinstance(v_,dict) and ES('dvol_bands'):
            try:
                import dvolband as DVB; d_=ahz_days(); v_['dvol']=DVB.bands(None if d_ is None else d_.close,DVB.load_dvol(f'{HOME}/data/collect/dvol.csv'))     # 9.9.5: C11 passed (7 days; 30 days weak)
            except Exception as e_: v_['dvol']=dict(ok=False,why=f'{type(e_).__name__}: {e_}'[:160])
        return v_
    return cached('ahz_view',build,60)
def ahz_path(t0,t1):
    """The close at t1 and the lowest low and highest high of the minutes after t0 up to t1; None while t1 is not in the history yet."""
    m=CUR.get('m')
    if m is None or not len(m): return None
    a_,b_=ts_sec(t0),ts_sec(t1)
    if b_>m.index[-1]: return None
    i0=int(m.index.searchsorted(a_,side='right')); i1=int(m.index.searchsorted(b_,side='right')); w=m.iloc[i0:i1]
    if not len(w): return None
    return float(w.close.iloc[-1]),float(w.low.min()),float(w.high.max())
def ahz_hourly():
    a_=ahz(); made=a_.st.get('made')
    old=not made or (time.time()-pd.Timestamp(made,tz='UTC').timestamp())>22*3600
    if old and (not R99.get('ahz_busy') or time.time()-R99.get('ahz_t',0)>7200):
        R99['ahz_busy']=True; R99['ahz_t']=time.time()
        def job_():
            try: return ahz_build_job()
            finally: R99['ahz_busy']=False
        JOBS.thread('allhz_build',job_,wait=3600,tries=2)
    v_=ahz_view(); a_.record(v_); a_.grade(ahz_path); return v_
def tfs():
    if R99.get('tfs') is None: R99['tfs']=TFS.TFSim(HOME)
    return R99['tfs']
MCLOSE=[None,None]
def minute_close_at():
    """close_at(ts) from the minute candles in memory (re-indexed only when a new minute arrived): for grading the horizons' bands."""
    m_=CUR.get('m')
    if m_ is None or not len(m_): return None
    if MCLOSE[0]!=m_.index[-1]: s_=m_.close.astype(float).copy(); s_.index=pd.DatetimeIndex(s_.index).floor('min'); MCLOSE[0]=m_.index[-1]; MCLOSE[1]=s_[~s_.index.duplicated(keep='last')]
    ser=MCLOSE[1]
    def f(ts):
        try: v_=ser.get(pd.Timestamp(ts).floor('min')); return float(v_) if v_ is not None and v_==v_ else None
        except Exception: return None
    return f
def sigma_now():
    m_=CUR.get('m')
    if m_ is None or len(m_)<300: return None
    return HZM.sigma(m_.close.values[-6000:])
def future_bands():
    """The future map's 1, 7 and 30-day 10-90 bands (estimated from its 5/25/75/95 percentiles), from state/futuremap.json."""
    try:
        fm_=json.load(open(FMT,encoding='utf-8')); fan={int(r_[0]):r_ for r_ in (fm_.get('fan') or [])}; out={}
        for d_,h_ in ((1,1440),(7,10080),(30,43200)):
            r_=fan.get(d_)
            if r_: out[h_]=HZM.future_q10_q90(r_[1],r_[2],r_[4],r_[5])
        return out
    except Exception: return {}
def r53_now():
    try:
        b_=RGM.bands(hourly_closes()) or {}; return {int(k_)*60:(float(v_['q10']),float(v_['q90'])) for k_,v_ in b_.items()}
    except Exception: return {}
def r53t_now():
    """9.9.3 (Q10): the R53 band by volatility tercile (shadow), every 10 minutes."""
    if not RGM.SAFE.get('tercile'): return {}
    try:
        b_=cached('r53t_now',lambda: RGM.bands_tercile(hourly_closes()) or {},600); return {int(k_)*60:(float(v_['q10']),float(v_['q90'])) for k_,v_ in b_.items()}
    except Exception: return {}
def r62_roll():
    """9.9.3 (R62): the rolling 365-day recalibration of R62's quantiles, once a day."""
    if not HZM.SAFE.get('rolling'): return None
    m_=CUR.get('m')
    if m_ is None or len(m_)<3000: return None
    def mk():
        n_=min(len(m_),400*1440); return HZM.rolling_q(m_.close.values[-n_:],m_.index[-n_:])
    try: return cached('r62_roll',mk,86400) or None
    except Exception: log('r62 rolling',traceback.format_exc()[-300:]); return None
def horizons_view():
    def build():
        return hzm().view(S.get('price'),sigma_now(),minute_close_at(),r53_rows=rgm().rows(),r53_now=r53_now(),future_now=future_bands(),
                          r53t_rows=rgm().rows('t') if RGM.SAFE.get('tercile') else None,r53t_now=r53t_now(),q_roll=r62_roll())
    return cached('horizons_view',build,60)
def liq_view():
    def build():
        pr=CUR.get('pr')
        if pr is None: return dict(ok=False,why='הנתונים עוד נטענים')
        d=pr['d']; d=d[d.index+pd.Timedelta(days=1)<=pd.Timestamp.now(tz='UTC')]
        return LQM.build(LQM.load(HOME),d,S.get('price'))
    return cached('liq_view',build,3600)
def books_view():
    def build():
        out=dict(ok=False,why='אין חשבון אמיתי')
        if LVB: out=BKS.account(f'{LVB.dir}/history_twin.csv')
        try:
            s7=LOOP.series('v7'); pr=CUR.get('pr')
            if pr is not None and len(s7)>1:
                d=pr['d'].close.astype(float).copy(); d.index=pd.DatetimeIndex(d.index).normalize().tz_localize(None) if pd.DatetimeIndex(d.index).tz is not None else pd.DatetimeIndex(d.index).normalize()
                out['v7_paper']=BKS.of_series(s7,d)
        except Exception: pass
        return out
    return cached('books_view',build,120)
def pathwin_view(q):
    m_=CUR.get('m')
    ln=q('len') or '60m'; st=q('start') or None; sec=q('sec') or None
    if not sec and str(ln).strip().lower().endswith('s'): sec=str(ln).strip()[:-1]          # '90s' = a window of seconds, from the recordings
    if sec: return PWN.seconds_window(f'{HOME}/data/record',int(float(sec)),q('from'))
    return PWN.window(m_,ln,start=st) if m_ is not None else dict(ok=False,why='הנתונים עוד נטענים')
def tfsim_view(): return tfs().view()
def family_split_view():
    """9.9.1 (board rec 52): the gap of every circle family against V7, split into direction (in dollars), cost and timing, for the
    families whose daily exposure is recorded (from 9.9.1 on)."""
    pr=CUR.get('pr')
    if pr is None: return dict(ok=False,why='הנתונים עוד נטענים')
    cl_=pr['d'].close.astype(float).copy(); ix_=pd.DatetimeIndex(cl_.index); cl_.index=(ix_.tz_localize(None) if ix_.tz is not None else ix_).normalize()
    s7=LOOP.series('v7'); e7=LOOP.exposure_series('v7'); rows=[]
    if len(e7)<10: return dict(ok=False,why=f'החשיפה היומית של V7 נרשמת מ-9.9.1: {len(e7)} ימים מתוך 10',rows=[])
    for f_ in LOOP.st['ledger']:
        if f_=='v7': continue
        ef=LOOP.exposure_series(f_)
        if len(ef)<10: continue
        r_=LRN.split_gap(s7,LOOP.series(f_),e7,ef,cl_)
        if r_: rows.append(dict(key=f_,label=LP.FAM.get(f_,{}).get('label',f_),**r_))
    return dict(ok=True,rows=sorted(rows,key=lambda r: -r['total_pts']),note='הפער בנקודות מההתחלה (המשפחה פחות V7): כיוון = מה שהחשיפה השונה הרוויחה בדולרים על התנועה של כל יום; עלות = הפרש העמלות (לא נרשם למשפחות, ולכן בתוך התזמון); תזמון = השאר.')
def cached(key,fn,ttl=300):
    with R99L:
        c_=R99['t'].get(key)
        if c_ and time.time()-c_[0]<ttl: return c_[1]
    v_=fn()
    with R99L: R99['t'][key]=(time.time(),v_)
    return v_
def weekly_state(cl):
    try: p_=FAC.t_weekly(cl.astype(float)); return int(p_.iloc[-1]) if len(p_) else None
    except Exception: return None
def hourly_closes():
    m=CUR.get('m')
    if m is None or not len(m): return None
    return cached('hourly_closes',lambda: RGM.hourly(m.iloc[-24*60*820:]),120)          # one resample of ~1.2M minutes per 2 minutes, not per page load
def forward_texts():
    f2=S.get('steps_f2') or {}; f3=(R99.get('f3') or {}).get('verdict')
    try: f1=next((t_.get('result') for t_ in REG.TESTS if t_['id']=='F1'),None); lv=((LOOP.st.get('verdicts') or {}).get('mom_w') or {}).get('verdict'); f1=f'F1: {lv}' if lv else 'F1: רץ (90 ימים)'
    except Exception: f1='F1: רץ'
    return dict(F1=f1,F2='F2: '+', '.join(f"{k_} {v_.get('verdict')}" for k_,v_ in f2.items()) if f2 else 'F2: מתחיל',F3='F3: '+(f3 or 'מחכה ל-7 ימי הקלטה'),F4='F4: '+(((R99.get('f4') or {}).get('verdict') or {}).get('verdict') or 'מתחיל בריצה היומית'),factory='המפעל: '+str(len(fac().read('results.jsonl')))+' מבחנים')
def rc99_pre(cl,days7,m,dc):
    """Before the manager: the ranges, the state, the day's plan, the stress replay (they go into its questions)."""
    try:
        hc=hourly_closes(); R99['ranges']=RGM.bands(hc) if hc is not None else None
        sp=PBK.state_probs(cl.astype(float)); R99['state']=sp; pbv=cached('playbook',lambda: PBK.view(HOME,cl.astype(float)),3600)
        R99['playbook_row']=next((r_ for r_ in pbv.get('rows') or [] if sp and r_['key']==sp['top']),None)
        day_next=(dc.index[-1]+pd.Timedelta(days=1)); plan=TGT.day_plan(dc[['open','high','low','close']],day_next,float(cl.iloc[-1])); pln().write(plan); R99['plan']=plan
        st_=(LVB.status or {}) if LVB else {}; b_=(LVB.last_bal if LVB else None) or {}
        acct,as_=stress_account(days7,float(cl.iloc[-1]))
        dn_,ds_=account_dd(days7); R99['stress']=STR.view(HOME,cl.astype(float),acct,dn_); R99['stress'].update(dd_source=ds_,account_source=as_)
    except Exception: log('9.9 pre',traceback.format_exc()[-400:])
def stress_account(days7=None,px=None):
    """The balances the stress replay uses: the real account's when it has any, else V7's paper book (its value split by its target)."""
    b_=(LVB.last_bal if LVB else None) or {}
    u_=(b_.get('USD') or {}).get('total'); c_=(b_.get('BTC') or {}).get('total')
    if b_ and ((u_ or 0)+(c_ or 0))>0: return dict(usd=u_,btc=c_),'החשבון האמיתי'
    try:
        d7=days7 if days7 is not None else CUR['r7']['days']; v_=float(pd.to_numeric(d7['value'],errors='coerce').dropna().iloc[-1]); t_=float(pd.to_numeric(d7['target'],errors='coerce').ffill().iloc[-1])
        t_=t_/100 if t_>1.0001 else t_; px=px or float(S.get('price') or 0)
        if v_>0 and px>0: return dict(usd=v_*(1-t_),btc=v_*t_/px),'ספר הנייר של V7'
    except Exception: pass
    return None,None
def account_dd(days7=None):
    """The drawdown from the peak now (%, <= 0) for the drawdown budget: the real account's own equity when it has a history, else V7's paper days."""
    try:
        p_=f'{LVB.dir}/history_twin.csv' if LVB else None
        if p_ and os.path.exists(p_):
            if ES('dd_flow_adjusted',True):
                # V0.08: without the deposits and withdrawals (as the executor's own drawdown since 9.9.4), one row per bar, and only since the
                # account's current start: on 13.12 a transfer out of the account and rows merged from other installs read as a deep drawdown
                h_=pd.read_csv(p_,usecols=['t','real']); h_['t']=pd.to_datetime(h_['t'],utc=True,errors='coerce'); h_['real']=pd.to_numeric(h_['real'],errors='coerce')
                h_=h_.dropna(); h_=h_[h_.real>0].drop_duplicates('t',keep='last').set_index('t').sort_index()
                s0_=max(float(LVB.st.get('started_at') or 0),float(LVB.st.get('perf_from') or 0)) if LVB else 0.
                if s0_: h_=h_[h_.index>=pd.Timestamp(float(s0_),unit='s',tz='UTC')]
                fl_=[(float(f_['t']),float(f_['usd'])) for f_ in (LVB.st.get('flows') or []) if f_.get('t') is not None and f_.get('usd')] if LVB else []
                r_=BKS.without_flows(h_.real,fl_) if len(h_) else h_.real
                if len(r_)>=2: return round(float(r_.iloc[-1]/r_.cummax().iloc[-1]-1)*100,2),'החשבון האמיתי'
            else:
                h_=pd.to_numeric(pd.read_csv(p_)['real'],errors='coerce').dropna(); h_=h_[h_>0]
                if len(h_)>=2: return round(float(h_.iloc[-1]/h_.cummax().iloc[-1]-1)*100,2),'החשבון האמיתי'
        d7=days7 if days7 is not None else ((CUR.get('r7') or {}).get('days'))
        if d7 is not None and 'value' in d7:
            v_=pd.to_numeric(d7['value'],errors='coerce').dropna()
            if len(v_)>=2: return round(float(v_.iloc[-1]/v_.cummax().iloc[-1]-1)*100,2),'ספר הנייר של V7'
    except Exception: pass
    return None,None
def rc99_daily(cl,days7,m,dc):
    """Once a day after the manager: the research factory, the learning loop (debrief, weekly report), the forward test F3."""
    try:
        er_=(ERR.view(HOME) or {}).get('ideas'); v7v=days7.value.astype(float) if 'value' in days7 else None      # V7's live paper days (since the install): for the paper comparison
        if v7v is not None: v7v.index=pd.DatetimeIndex(v7v.index); v7v=v7v[v7v.index.isin(dc.index)]
        v7h=R99.get('v7_hist')                                                       # V7 over the history (from 2016): for the test's report and Level 2
        paper7={}
        for i_ in fac().st['ideas'].values():
            s_=pd.Timestamp(i_['paper']['start'],tz='UTC')
            if v7v is not None and len(v7v[v7v.index>=s_])>1: w_=v7v[v7v.index>=s_]; paper7[i_['paper']['start']]=dict(ret=float(w_.iloc[-1]/w_.iloc[0]-1),dd=HNS.dd(w_.values))   # V7 over the same days: return and drawdown
        try: r_=(LVB.fee_model() if LVB else {}).get('rate'); fee_=float(r_) if r_ is not None else .0025
        except Exception: fee_=.0025
        ctx_=dict(state=(R99.get('state') or {}).get('top'),fee=fee_,sources=len([k_ for k_,v_ in ((C[0].status if C and C[0] is not None else {}) or {}).items() if isinstance(v_,dict) and v_.get('ok')]) or None)
        r_=fac().step(cl.astype(float),v7=v7h,error_ideas=er_,ai_notes=[n_.get('text') for n_ in (AIB.st.get('notes') or [])][-20:],v7_paper=paper7,ctx=ctx_)
        if r_: log('factory',r_['auto_id'],'passed' if r_['passed'] else 'failed')
        for d_ in fac().st.get('demoted_now') or []:                               # 9.9.3 (N8): the decay watch against the test's promise
            stop_=bool(RSF('factory').get('decay_stops_experiment',False)) and d_.get('from_state')=='experiment'
            if stop_:
                for b_ in list(ACCTS.values()):
                    if (b_.st.get('experiment') or {}).get('id')==d_['id'] and (b_.st.get('experiment') or {}).get('state')=='on': b_.stop_experiment('נחלש מול ההבטחה של המבחן (CUSUM)',by='bot'); fac().stop_experiment(d_['id'],'נחלש מול ההבטחה של המבחן')
            tg(f"🏭 מפעל: '{d_['text']}' ירד שלב ({d_['from_state']} → {d_['to']}): {d_['why']}"+(' · הניסוי בכסף נעצר' if stop_ else (' · הניסוי בכסף ממשיך עד שתעצור אותו' if d_.get('from_state')=='experiment' else '')))
        REG.register_auto(fac().registry_rows())
    except Exception: log('factory',traceback.format_exc()[-500:])
    try:
        day=str(dc.index[-1].date()); tg_=pd.to_numeric(days7['target'],errors='coerce').ffill() if 'target' in days7 else None
        xp=None if tg_ is None or not len(tg_) else float(tg_.iloc[-1])*(100 if tg_.abs().max()<=1.0001 else 1)
        rb=LRN.debrief(day,cl.astype(float),xp,forecast=S.get('shrink1d'),ranges=None,state=(R99.get('state') or {}).get('top'),events=None)
        lrn().add_debrief(rb)
        if pd.Timestamp(day).dayofweek==6:
            fam={}
            try:
                for k_ in ('v7','hv_shadow','v7m_half','mom_w','ai_local'):
                    s_=LOOP.series(k_)
                    if s_ is not None and len(s_)>7: fam[LP.FAM.get(k_,{}).get('label',k_)]=round(float(s_.iloc[-1]/s_.iloc[-8]-1)*100,2)
            except Exception: pass
            core_=fam.get(LP.FAM['v7']['label']); lv_=None
            try:
                lv_=((BKS.account(f'{LVB.dir}/history_twin.csv') if LVB else {}) or {}).get('excess_usd')     # 9.9.1: the basket line from the two books (9.9 read a field that did not exist)
            except Exception: pass
            lrn().weekly(day,dict(line=lv_,dd_pct=None,families=fam,core_week_pct=core_,factory=dict(tested=len(fac().read('results.jsonl')),passed=sum(1 for x in fac().read('results.jsonl') if x.get('passed'))),f1=forward_texts()['F1'],f2=forward_texts()['F2']))
    except Exception: log('learning',traceback.format_exc()[-400:])
    try:                                                                        # F4 (addendum 6): open interest's 7-day fall, recorded before its outcome, graded after 10 days
        f4_=F4M.F4(HOME); oi_=F4M.oi_daily(HOME); st_=F4M.state(oi_); f4_.record(str(dc.index[-1].date()),float(cl.iloc[-1]),st_)          # the state known at that close (OI up to its own last day), and that close
        R99['f4']=f4_.view(cl.astype(float).set_axis(pd.DatetimeIndex(cl.index).normalize()),oi_)
    except Exception: log('F4',traceback.format_exc()[-300:])
    try: R99['f3']=EXE.guard_test(f'{HOME}/data/record')
    except Exception: log('F3',traceback.format_exc()[-300:])
    try: JOBS.thread('tfsim',lambda m_: tfs().step(m_,f'{HOME}/data/record'),m,tries=0,exclusive=False)      # 9.9.1: the all-timeframes table, once a day, in the background
    except Exception: log('tfsim',traceback.format_exc()[-300:])
def bpd():
    """V0.11 stage 2 (S2F, enforce.band_pid): the weight-0 forward log of B7.5-4h (bandpid.py), or None while it is off"""
    if EN('band_pid')=='off': return None
    if R99.get('bpd') is None: R99['bpd']=BPD.Log(HOME,late_s=POL.param('band_pid.late_s',conf))
    return R99['bpd']
def band_pid_job(m):
    """after every closed hour, in the background: the hour is given to the forecaster and one row is written, no matter what any decision does. The first run of a
    process walks the whole history (about a second of work). Nothing reads its result but the page of the targets."""
    try:
        b_=bpd()
        if b_ is not None: b_.tick(m)
    except Exception: log('band pid',traceback.format_exc()[-300:]); R99.pop('bpd',None)          # a half-made state is not kept: the next hour starts again from the history
def rc99_hourly(m):
    """Every new hour: write the 1h/4h ranges (graded later). The manager's event loop runs every minute (rc99_loop)."""
    try:
        hc=RGM.hourly(m.iloc[-24*60*820:]); b_=rgm().record(hc,at=m.index[-1])          # 9.9.3 (R6): the minute of the band's price
        if b_: R99['ranges']=b_
    except Exception: log('9.9 hourly',traceback.format_exc()[-400:])
FILLS_N=[None,0]
def fills_count():
    """Fills in the main account's journal, re-read only when the file changed (the loop asks every minute)."""
    try:
        p_=f'{LVB.dir}/journal.csv' if LVB else None
        if not p_ or not os.path.exists(p_): return 0
        mt_=os.path.getmtime(p_)
        if FILLS_N[0]!=mt_: FILLS_N[0]=mt_; FILLS_N[1]=sum(1 for r_ in CCH.read_journal(p_) if r_.get('kind')=='fill')
        return FILLS_N[1]
    except Exception: return FILLS_N[1]
def rc99_loop(m=None,t=None,px=None):
    """9.9 (board rec 21), 9.9.1: every minute and on every fill (the tick thread below checks every 3 seconds; the 5-minute bar calls it
    too), the manager looks again when something happened since its last look: a move of more than 2 hourly sigmas, a fill, an event
    within the hour, a change of market state, a new V7 target. Logged with the reason; in shadow (no order)."""
    try:
        if m is not None: t=str(m.index[-1])[:16]; px=float(m.close.iloc[-1])
        if t is None or not px: return
        with R99L:
            if R99.get('loop_seen')==(t,fills_count()): return
            R99['loop_seen']=(t,fills_count())
        last=R99.get('loop_last') or ((PMG.loop_rows(HOME,1) or [None])[-1]); px_=float(px); sp=R99.get('state') or {}      # after a restart: the last row on disk
        try: nxt=[e_ for e_ in EVT.upcoming(None,1,UEV.rows) if e_.get('in_h') is not None and e_['in_h']>=0][:1]
        except Exception: nxt=[]
        fills=fills_count()
        now=dict(t=str(t)[:16],price=px_,sigma_1h_pct=((R99.get('ranges') or {}).get(1) or {}).get('sigma_pct'),fills=fills,state=sp.get('top'),state_he=PBK.label(sp['top']) if sp.get('top') else None,v7_target=(S.get('v7') or {}).get('target'),
                 event_in_h=nxt[0]['in_h'] if nxt else None,event=nxt[0].get('name') if nxt else None)
        tr=PMG.triggers(last,now)
        if tr:
            rows=PMG.load(HOME); lastdec=rows[-1] if rows else {}
            PMG.loop_log(HOME,dict(now,why=tr,action=lastdec.get('action'),answer=((lastdec.get('map7') or [{}])[0]).get('a')))
            R99['loop_last']=now
        elif last is None: R99['loop_last']=now
        try: hzm().record(str(t)[:16],px_,sigma_now())                                 # 9.9.1: R62's band for every horizon that came due
        except Exception: log('horizons',traceback.format_exc()[-300:])
        try:                                                                           # 9.9.3: R62 with the rolling calibration, recorded and graded beside it (shadow)
            q_=r62_roll(); sg_=sigma_now()
            if q_ and sg_ and px_: hzm().record_model('R62r',str(t)[:16],px_,{h_:(v_['lo'],v_['hi']) for h_,v_ in HZM.bands(px_,sg_,tuple(h for h in HZM.LIVE_H if h in q_),q=q_).items()})
        except Exception: log('horizons R62r',traceback.format_exc()[-300:])
    except Exception: log('9.9 loop',traceback.format_exc()[-400:])
def loop_tick():
    """9.9.1: the event loop's own clock: every 3 seconds, a new minute or a new fill sends the manager to look again (rc99_loop)."""
    while True:
        try:
            px_=S.get('price')
            if px_: rc99_loop(t=str(pd.Timestamp.now(tz='UTC').floor('min'))[:16],px=float(px_))
        except Exception: log('loop tick',traceback.format_exc()[-300:])
        time.sleep(3)
def rc99_ctx():
    return dict(weekly_state=weekly_state(CUR['pr']['d'].close) if CUR.get('pr') else None,ranges={f'{k_}h':v_ for k_,v_ in (R99.get('ranges') or {}).items()},state=R99.get('state'),
                state_label=PBK.label(R99['state']['top']) if R99.get('state') else None,playbook_row=R99.get('playbook_row'),plan=R99.get('plan'),stress=R99.get('stress'),forward=forward_texts())
def v7_daily(dc):
    """V7 over the whole history (from 2016, computed once a day in daily_expect) on the given days, for the factory's report and Level 2;
    None until the first daily run (the factory then writes no comparison, and an idea cannot become a candidate)."""
    try:
        v=R99.get('v7_hist')
        if v is None or not len(v): return None
        v=v.copy(); v.index=pd.DatetimeIndex(v.index); return v[v.index.isin(dc.index)]
    except Exception: return None
def factory_view():
    v_=fac().view(); v_['registry_auto']=len(REG.AUTO)
    live_={}                                                                    # what the executor itself holds (the loss cap can end an experiment there)
    for n_,b_ in ACCTS.items():
        ex_=(b_.st.get('experiment') if b_ else None)
        if ex_: live_[n_]=dict(ex_,acct=n_)
    v_['experiments_live']=live_; v_['accounts']=[n_ for n_ in ACCTS if n_!='main']; return v_
def band_pid_due(m):
    """on the first bar that completes an hour, that hour's job, once"""
    hc_=(m.index[-1]+pd.Timedelta(minutes=1)).floor('1h')
    if EN('band_pid')=='off' or BHX.get('pid4')==hc_: return False
    BHX['pid4']=hc_; JOBS.thread('band_pid',band_pid_job,m,tries=0,exclusive=False); return True
def ranges_view():
    v_=cached('ranges_view',lambda: rgm().view(hourly_closes(),minute_close_at()),60); b_=bpd()
    return v_ if b_ is None else dict(v_,pid4=cached('band_pid_view',b_.view,60))          # V0.11 stage 2 (S2F): beside R53, weight 0
def targets_view():
    pr=CUR.get('pr')
    if pr is None: return dict(ok=False,why='הנתונים עוד נטענים')
    d=pr['d']; d=d[d.index+pd.Timedelta(days=1)<=pd.Timestamp.now(tz='UTC')]; b_=(LVB.last_bal if LVB else None) or {}
    st_=(LVB.st if LVB else {}) or {}; px_=S.get('price'); y0=None
    try:
        h_=pd.read_csv(f'{LVB.dir}/history_twin.csv') if LVB and os.path.exists(f'{LVB.dir}/history_twin.csv') else None
        if h_ is not None and len(h_):
            h_['t']=pd.to_datetime(h_['t'],utc=True); yy=h_[h_.t>=pd.Timestamp(time.strftime('%Y-01-01'),tz='UTC')]
            if len(yy) and pd.notna(yy.real.iloc[0]): y0=dict(start_value=float(yy.real.iloc[0]),start_px=float(yy.px.iloc[0]),value=float(yy.real.iloc[-1]) if pd.notna(yy.real.iloc[-1]) else None)
    except Exception: pass
    ctx=dict(year=y0,px=px_,v7_target_pct=(S.get('v7') or {}).get('target'),weekly_state=weekly_state(d.close),f1=forward_texts()['F1'],ranges={f'{k_}h':v_ for k_,v_ in (R99.get('ranges') or {}).items()},fill=None)
    return pln().view(d,ctx)
def playbook_view():
    pr=CUR.get('pr')
    if pr is None: return dict(ok=False,why='הנתונים עוד נטענים')
    d=pr['d']; d=d[d.index+pd.Timedelta(days=1)<=pd.Timestamp.now(tz='UTC')]
    def ex_():
        try:
            d7=CUR['r7']['days']; t_=pd.to_numeric(d7['target'],errors='coerce'); t_=t_*100 if t_.abs().max()<=1.0001 else t_; t_.index=pd.DatetimeIndex(d7.index); return t_   # V7's exposure by day, %
        except Exception: return None
    return cached('playbook_full',lambda: PBK.view(HOME,d.close.astype(float),ex_()),600)
def stress_view():
    v_=R99.get('stress')
    if v_ is None:
        pr=CUR.get('pr')
        if pr is None: return dict(ok=False,why='הנתונים עוד נטענים')
        dn_,ds_=account_dd(); ac_,as_=stress_account(None,float(pr['d'].close.iloc[-1])); v_=dict(STR.view(HOME,pr['d'].close.astype(float),ac_,dn_),dd_source=ds_,account_source=as_)
    return dict(v_,learning_decay=R99.get('decay'),expect_he=expect_floors_he())
def floors_days(b_,days_):
    """V0.11 stage 2 (S2F second fix round, S2F-N1): the days the performance page reads the expectation floors at. Its file starts again at a new starting point, so its own
    days (days_) gave the floors of the newer point also while the executor stops by the older ones: the floors in force instead. days_ itself without a newer point, or in 'off'"""
    try: return b_.expect_days((b_.clock()-float(b_.st['started_at']))/86400) if b_.perf_base()[1] and b_._expect_mode()!='off' else days_
    except Exception: return days_
def expect_floors_he():
    """V0.11 stage 2 (S2F second fix round, S2F-N1): the expectation floors of a real account by both dates, one line an account (livebot.expect_he), None while no account has a newer
    starting point"""
    out_=[]
    for n_,b_ in list(ACCTS.items()):
        try: x_=b_.expect_he()
        except Exception: x_=None
        if x_: out_.append(x_ if n_=='main' else f"{getattr(b_,'label',None) or n_}: {x_}")
    return ' · '.join(out_) or None
CNB={'board':None,'t':0,'log':None}
def consensus_sources():
    """9.9.13 (track 4): what each forecasting part says now, as one list (consensus.py). Every part is optional; one that fails is left out."""
    out=[]; now=time.time()
    def add(fn):
        try:
            r_=fn()
            for x_ in (r_ if isinstance(r_,list) else [r_]):
                if x_ and x_.get('value') is not None: out.append(x_)
        except Exception: pass
    add(lambda: dict(src='v7',label='V7 (יעד הליבה)',kind='exposure',h=720,value=float(CUR['r7']['days'].target.iloc[-1]),note='יעד היום'))
    oa_=oos_age_days(); stale_=oa_ is not None and oa_>3          # 9.9.15: a combined forecast built on a learner that stopped is not a view of today
    add(lambda: [] if stale_ else [dict(src=f"comb{int(x_['h'])}",label=f"התחזית המשולבת, {int(x_['h'])} ימים",kind='prob',h=24*int(x_['h']),value=float(x_['p_up'])/100,base=(((x_.get('history') or {}).get('all') or {}).get('rose') or 50.)/100,
                      note=x_.get('label')) for x_ in ((S.get('combined') or {}).get('rows') or [])])
    def p9_():
        n_=P9.st.get('now') or {}; pr_=n_.get('probs') or {}; b_=n_.get('base') or {}; r_=[]
        for k_,lb_ in (('dir0','מנוע 4 השעות'),('dir0e','מנוע 4 השעות, המודל העשיר')):
            if pr_.get(k_) is not None: r_.append(dict(src='p9_'+k_,label=lb_,kind='prob',h=4,value=float(pr_[k_]),base=float(b_.get(k_,.5)),age_s=round(now-pd.Timestamp(n_['t']).timestamp()) if n_.get('t') else None))
        return r_
    add(p9_)
    add(lambda: dict(src='ai_local',label='המוח המקומי',kind='exposure',h=24,value=float(AIL.st['paper'].get('exposure') or 0.)) if AIL.st.get('decisions') else None)
    add(lambda: dict(src='ai',label='מוח ה-AI',kind='exposure',h=24,value=float(AIB.st['paper'].get('exposure') or 0.)) if AIB.st.get('decisions') else None)
    add(lambda: dict(src='brain',label='המוח הרציף',kind='plan',h=4,value=bool((BRN.st.get('plan') or {}).get('trade')),note=f"צפי {(BRN.st.get('plan') or {}).get('exp_pct')}%") if BRN.st.get('plan') else None)
    # 9.9.14: the parts that were missing from the board
    add(lambda: dict(src='planner',label='מתכנן הפקודות',kind='plan',h=4,value=bool(int((P9.st.get('now') or {}).get('chosen',-1))>=0)) if P9.st.get('now') else None)
    def scn_():
        nv_=(SCN.now_view if SCN is not None else None) or {}; r_=[]
        for nm_,h_ in (('4 שעות',4),('24 שעות',24)):
            pb_=(((nv_.get('horizons') or {}).get(nm_) or {}).get('F1') or {}).get('probs')
            if pb_ and (pb_.get('up',0)+pb_.get('down',0))>0: r_.append(dict(src=f'scen{h_}',label=f'מנוע התרחישים, {nm_}',kind='prob',h=h_,value=pb_['up']/(pb_['up']+pb_['down']),base=.5,note=f"טווח {round(pb_.get('range',0)*100)}%"))
        return r_
    add(scn_)
    def ang_():
        g_=(ANG_view(full=True) or {}).get('grids') or {}; r_=[]; hh_=dict(zip(('1h','4h','1d','3d','7d','30d'),(1,4,24,72,168,720)))
        for gd_ in g_.values():
            for k_,o_ in ((gd_ or {}).get('outcomes') or {}).items():
                if k_ in ('1d','7d','30d') and isinstance(o_,dict) and o_.get('up_share') is not None:
                    r_.append(dict(src='analog_'+k_,label=f'מצבים דומים, {k_}',kind='prob',h=hh_[k_],value=float(o_['up_share'])/100,base=.52,note='הקשר בלבד: לא עבר מבחן; נמדד כאן קדימה'))
        return r_
    add(ang_)
    def arn_():                                            # 9.9.18: the arena's meta account votes only after it passed the arena's own judge
        o_=arena().out or {}; m_=o_.get('meta') or {}
        return dict(src='arena_meta',label='הזירה: המנוע שמעל המנועים',kind='exposure',h=24,value=(1. if m_.get('pos_now',0)>.25 else 0. if m_.get('pos_now',0)<-.25 else .25),note=m_.get('follows')) if m_.get('champion') else None
    add(arn_)
    add(lambda: L28.sources(x28_l28()) if cfgv('learn28','consensus',True) else [])
    add(lambda: GB28.sources(x28_file('state/gbm28.json','gbm28')) if cfgv('models28','consensus',True) else [])      # V0.03: the new models, graded rows without a vote
    add(lambda: AN2.sources(x28_file('state/analog2.json','analog2')) if cfgv('models28','consensus',True) else [])      # 9.9.24: one row per frame whose table has enough cases now (novote: graded like every source, votes only after a promoted lesson)
    add(lambda: CRW.sources(f'{HOME}/data/collect/metrics_daily.csv') if cfgv('crowd','on',True) else [])      # V0.05: against the crowd, and the top traders against it (no vote)
    if ES('one_clean_voters'):      # V0.06: parts that failed their test (analog, scenarios) and 'plan' parts (they can only lean up) are graded with no vote
        for x_ in out:
            if x_.get('kind')=='plan' or str(x_.get('src') or '').startswith(('analog_','scen')): x_['novote']=True
    return out
ONEX={'p':None}; RSX={'r':None}
def one_paper():
    if ONEX['p'] is None: ONEX['p']=CNS.OnePaper(HOME)
    return ONEX['p']
def one_daily(day,px):
    """9.9.14 (track 4): the one decision on paper: V7's target, moved one step when the other parts lean together (consensus.one)."""
    b_=consensus_now(); t_=float(CUR['r7']['days'].target.iloc[-1])
    v7v_=None
    try: v7v_=float(LOOP.series('v7').iloc[-1])
    except Exception: pass
    d_=CNS.one(b_,t_,consensus_log().record(),mult=x28_mult()); v_=one_paper().step(day,px,d_,v7_value=v7v_)
    if v_: LOOP.record(day,{'one':float(v_)},{'one':float(d_['exposure'])*100})
    return d_
def one_route(tg_):
    """9.9.16 (the user's decision 'now'): the one decision on real money. The real core's target = V7's target moved by stake x step
    (consensus.stake: evidence x conviction, 0 when it fell 3 points behind V7). None when the route is not 'real' or there is no step."""
    if not ES('consensus') or tg_ is None: return None
    P_=one_paper(); r_={**CNS.ROUTE,**(conf.get('one') or {}),**(P_.st.get('route') or {})}      # V0.06: one merge (the same key given twice as keyword arguments raised TypeError, swallowed: the route died in silence)
    if r_.get('mode')!='real': return None
    rs_=(P_.st.get('route') or {}).get('real_since_v006')
    if ES('one_paper_v006') and not (rs_ and time.time()-float(rs_)>=float(cfgv('governance','delay_h',24))*3600): return None      # V0.06: no test stands behind it: real money only after the user chooses it again on V0.06 (risk up: in force 24 hours later)
    if time.time()-ONEX.get('rec_t',0)>600: ONEX['rec']=consensus_log().record(); ONEX['rec_t']=time.time()
    d_=CNS.one(consensus_now(),float(tg_),ONEX.get('rec'),mult=x28_mult()); vd_=(LOOP.st.get('verdicts') or {}).get('one') or {}
    t_=((vd_.get('vs_bench') or {}).get('t') if vd_.get('vs_bench') else (vd_.get('interim') or {}).get('t'))
    vp_=None
    try: vp_=float((CUR.get('pr') or {})['vol'].dropna().iloc[-1])*100
    except Exception: pass
    s_=CNS.stake(d_,t_,P_.st.get('rel_dd_pts'),bool((P_.st.get('route_now') or {}).get('stopped')),r_,vol_pct=vp_)
    out_=dict(target=CNS.route_target(tg_,d_,s_),v7=round(float(tg_),4),step=d_.get('step') if d_ else 0.,score=d_.get('score') if d_ else None,**s_)
    if ES('one_down_only',True): one_down(out_,tg_,d_,t_,P_,r_,vp_)      # V0.11 (RISK-1): no step above V7 without the user's approval on record
    prev_=P_.st.get('route_now') or {}
    if (prev_.get('target'),prev_.get('stopped'))!=(out_['target'],out_['stopped']):
        P_.st['route_now']=dict(out_,t=time.strftime('%Y-%m-%d %H:%M',time.gmtime())); P_._save()
        if out_['target']!=out_['v7'] or prev_.get('target') not in (None,prev_.get('v7')) or out_['stopped']!=bool(prev_.get('stopped')):
            m_=f"🎯 ההחלטה האחת (כסף אמיתי): יעד הליבה {out_['target']*100:.0f}% (V7: {out_['v7']*100:.0f}%). {out_['why']}"; log('one route',m_); tg(m_)
    return out_ if out_['target'] is not None and abs(out_['target']-out_['v7'])>1e-9 else None
def one_down(out_,tg_,d_,t_,P_,r_,vp_):
    """V0.11 (stage 0, RISK-1; engine_safety.one_down_only, default on; off = V0.10). The route defaults to 'real' and its stake has a floor
    (12.5% of a step even with negative evidence), so a step ABOVE V7 moved real money with no approval of the user on record (a body
    {mode: 'real'}, or config.json's "one"). Without the approval record (consensus.approved: written only when the user's click came
    through the governance delay, one_apply) the target is never above V7's own spot target: a step below V7 still lowers exposure. With
    it, a step above V7 is never larger than the stake and the limit the approval covers (a larger stake or limit set later, or in
    config.json, does not widen it). out_ is changed in place."""
    ap_=CNS.approved(P_.st.get('route')); out_['down_only']=ap_ is None
    if out_.get('target') is None: return out_
    if ap_ is None:
        if out_['target']>float(tg_)+1e-12:
            out_.update(raw_target=out_['target'],target=CNS.down_only(out_['target'],tg_),why=str(out_.get('why') or '')+' · רק הורדה מתחת ל-V7: צעד מעל V7 בכסף אמיתי רק אחרי האישור שלך (דף "למידה")')
        return out_
    if out_['target']>float(tg_)+1e-12:
        try: ms_=min(float(r_.get('max_stake') or 0.),float(ap_.get('max_stake'))); cp_=min(float(r_.get('cap_pts') or 0.),float(ap_.get('cap_pts')))
        except Exception: ms_=cp_=0.
        if not ms_>0: ms_=0.
        c_=dict(r_,max_stake=ms_,cap_pts=cp_ if cp_>0 else .5,resume_pts=(cp_ if cp_>0 else .5)/2)
        s2_=CNS.stake(d_,t_,P_.st.get('rel_dd_pts'),bool((P_.st.get('route_now') or {}).get('stopped')),c_,vol_pct=vp_); t2_=CNS.route_target(tg_,d_,s2_)
        if t2_ is not None and t2_<out_['target']-1e-12: out_.update(raw_target=out_['target'],target=max(float(tg_),t2_),approved_cap=True)
    return out_
def one_view():
    """the one decision for the pages (/api/research, the research row); V0.11 (RISK-1): with engine_safety.one_down_only on, also whether
    the real route may only lower, its approval record, and the request that waits for it (off: V0.10's view)"""
    v_=one_paper().view()
    if not ES('one_down_only',True): return v_
    ap_=CNS.approved(one_paper().st.get('route'))
    return dict(v_,down_only=ap_ is None,approved=ap_,gov=gov_of('one_real'))
def one_on_real(P_=None):
    """V0.11 (RISK-1 fix round): the one decision's real route is in real money as the user chose it: its mode is 'real' (the route, config.json's
    "one" and the default merged, as one_route reads it) and, with engine_safety.one_paper_v006 on, it was chosen on V0.06 or later (its clock
    real_since_v006 runs). An approval of steps above V7 is asked and applied only then: it never turns the route on, and a 'leave real' is
    never undone by an approval asked before it."""
    P_=P_ or one_paper(); rt_=P_.st.get('route') or {}
    if {**CNS.ROUTE,**(conf.get('one') or {}),**rt_}.get('mode')!='real': return False
    return not ES('one_paper_v006') or bool(rt_.get('real_since_v006'))
ONE_NOT_REAL='המסלול של ההחלטה האחת לא בכסף אמיתי עכשיו: האישור לצעד מעל V7 חל רק כשהמסלול במצב "real" (קבע "real" קודם, ואז אשר)'
def _one_cancel(why):
    """V0.11 (RISK-1 fix round): the waiting request for steps above V7 ends (lowers risk). A cancel that fails (governance.json open in another
    program, a full disk) does not stop the de-risking change it goes with; the request it leaves is not applied (_gov_one_apply reads the route
    and its revoked_t)."""
    try: last_word('main',why,act='one_off',only=lambda k_,p_: k_!='one_real'); return gov_cancel('one_real',why)          # V0.11 last checks (S2E-E1): and a waiting approval of its route
    except Exception as e_:
        log('one route','cancel failed',repr(e_)[:160]); return dict(ok=False,cancelled=False,error=repr(e_)[:160])
def one_set(b):
    """9.9.16: the user manages the one decision's real route (/api/one: mode, the largest stake, the limit behind V7).
    V0.11 (stage 0, RISK-1; engine_safety.one_down_only, default on; off = V0.10: set_route only). The mode, stake and limit are set as
    before, but they never let the route step above V7 by themselves (one_down). approve: true asks for steps above V7: it raises risk,
    so it needs the click approval (consent 'one_real') and takes effect after the governance delay (24 hours, cancellable on the control
    page; at once when the delay is off); it covers the route's stake and limit as they are when asked. approve: false, or a mode other
    than 'real', ends the approval and a waiting request at once (lowering risk).
    V0.11 (RISK-1 fix round): the de-risking change and the cancel are one step under the governance lock, so the minute's apply (under the
    same lock) comes wholly before it (and the change then ends the approval) or after it (and finds nothing waiting). A cancel that fails
    does not stop the change, and the request it leaves is not applied (_gov_one_apply). approve: true is refused while the route is not in
    real money (one_on_real): one click no longer also turns the real route on 24 hours later."""
    if not ES('one_down_only',True): return one_paper().set_route(b.get('mode'),b.get('max_stake'),b.get('cap_pts'))
    P_=one_paper()
    if 'approve' in b and not b.get('approve'):
        with GOV_LK:
            cx_=_one_cancel('ביטלת את האישור')
            try: r_=P_.revoke()
            except Exception as e_: r_=dict(ok=False,revoked=CNS.approved(P_.st.get('route')) is None,error=f'האישור בוטל עכשיו, אבל לא נשמר בקובץ ({type(e_).__name__}): נסה שוב')
        r_['cancelled']=bool(cx_.get('cancelled'))
        if cx_.get('error'): r_['cancel_error']=cx_['error']
        r_['gov']=gov_of('one_real'); return r_
    if b.get('mode') is not None or b.get('max_stake') is not None or b.get('cap_pts') is not None:
        leave_=b.get('mode') in ('off','paper')
        with GOV_LK:
            cx_=_one_cancel('ההחלטה האחת הועברה ל-'+str(b.get('mode'))) if leave_ else {}
            r_=P_.set_route(b.get('mode'),b.get('max_stake'),b.get('cap_pts'),down_only=True)
        if leave_:
            r_=dict(r_,cancelled=bool(cx_.get('cancelled')),gov=gov_of('one_real'))
            if cx_.get('error'): r_['cancel_error']=cx_['error']
            return r_
        if not r_.get('ok'): return r_
    else: r_=dict(ok=True)
    if not b.get('approve'): return dict(r_,gov=gov_of('one_real'),down_only=CNS.approved(P_.st.get('route')) is None)
    if not one_on_real(P_): return dict(ok=False,code='not_real',error=ONE_NOT_REAL,gov=gov_of('one_real'))
    rt_={**CNS.ROUTE,**(conf.get('one') or {}),**(P_.st.get('route') or {})}
    a_=dict(max_stake=float(rt_.get('max_stake') or 0.),cap_pts=float(rt_.get('cap_pts') or 0.),t_f=time.time())
    if not gov_delay_on():
        if not CNSN.ok('one_real',b.get('confirm')): return dict(ok=False,error=consent_err('one_real'),need_confirm=True)
        with GOV_LK:
            if not one_on_real(P_): return dict(ok=False,code='not_real',error=ONE_NOT_REAL,gov=gov_of('one_real'))
            r_=one_apply(a_,asked=time.time(),how='click')
            if (r_ or {}).get('ok'): route_click_approval('one_real','main')      # V0.11 stage 2 (S2C, M9)
        r_['gov']=gov_of('one_real'); return r_
    r_=gov_request('one_real','ההחלטה האחת: צעד מעל V7 בכסף אמיתי',a_,check=lambda: CNSN.ok('one_real',b.get('confirm')),err=consent_err('one_real'),
                   pre=lambda: None if ES('consensus') else 'ההחלטה האחת כבויה (engine_safety.consensus)')
    r_['gov']=gov_of('one_real'); return r_
def one_apply(a_,asked=None,gid=None,how='gov'):
    """V0.11 (RISK-1): the approval of steps above V7 is written (consensus.OnePaper.approve): when it was asked and applied, how (gov:
    the click and the 24 hours; click: the delay is off), and the largest stake and limit it covers"""
    try: ms_=min(1.,max(0.,float(a_.get('max_stake')))); cp_=min(20.,max(.5,float(a_.get('cap_pts'))))
    except Exception: return dict(ok=False,code='bad_args',error='מספר לא תקין')
    rec_=dict(t=round(time.time()),asked=round(float(asked or time.time())),how=how,id=gid,max_stake=ms_,cap_pts=cp_,
              t_s=time.strftime('%Y-%m-%d %H:%M',time.gmtime()))
    r_=one_paper().approve(rec_); log('one route approved',how,ms_,cp_)
    return r_
def _one_undo(P_,was_):
    """V0.11 (RISK-1 fix round): the approval back to how it was before the apply (the request was cancelled during it, or could not be recorded).
    Memory first (one_route reads it); a save that fails too is logged and does not hide the first error."""
    rr_=dict(P_.st.get('route') or {})
    if was_: rr_['approved']=was_
    else: rr_.pop('approved',None)
    P_.st['route']=rr_
    try: P_._save()
    except Exception as e_: log('one route','undo: save failed',repr(e_)[:160])
def _gov_one_apply(k_,p_):
    """V0.11 (RISK-1): a due request for steps above V7 is applied and recorded in one step under the governance lock (as the AI authority's,
    _gov_ai_apply): a cancel from another thread comes first (nothing applied) or finds nothing waiting; one that lands inside takes the
    approval back.
    V0.11 (RISK-1 fix round): not applied when the route is no longer in real money as the user chose it (one_on_real), when the approval was
    taken back after the request was asked (revoked_t: its cancel failed), or while the main account's trading is stopped (engine_safety.
    gov_stop_ends, as a harvest request); an approval whose save, or whose record in governance.json, fails is taken back before the error goes
    on (the minute records the request as failed and Telegram says "not applied", so the approval is not left on in memory)."""
    with GOV_LK:
        if not _gov_same(k_,p_): return dict(ok=False,code='gone',error='הבקשה בוטלה בינתיים')
        if not ES('one_down_only',True): return dict(ok=False,code='off',error='engine_safety.one_down_only כבוי: אין צורך באישור')
        P_=one_paper(); a_=p_.get('args') or {}; rt_=P_.st.get('route') or {}
        if not one_on_real(P_): return dict(ok=False,code='not_real',error='המסלול של ההחלטה האחת כבר לא בכסף אמיתי, ולכן האישור לצעד מעל V7 לא הופעל. אפשר לבקש שוב אחרי שהמסלול חוזר ל-"real".')
        try: rv_=float(rt_.get('revoked_t') or 0); ak_=float(a_.get('t_f') or p_.get('asked') or 0)
        except Exception: rv_,ak_=1.,0.
        if rv_ and rv_>=ak_: return dict(ok=False,code='revoked',error='ביטלת את האישור אחרי שהבקשה נשלחה, ולכן היא לא הופעלה')
        if ES('gov_stop_ends',True):
            b_=ACCTS.get('main') or LVB; hh_=b_._hard() if b_ is not None and hasattr(b_,'_hard') else []
            if hh_: return dict(ok=False,code='halt',error='המסחר בחשבון הראשי עצור ('+'; '.join(str(h_.get('reason') or h_.get('kind'))[:80] for h_ in hh_)+'), ולכן האישור לצעד מעל V7 לא הופעל. אחרי "המשך" אפשר לבקש שוב.')
        was_=rt_.get('approved')
        r_=one_apply(a_,asked=p_.get('asked'),gid=p_.get('id'),how='gov')      # a save that fails leaves memory as it was (OnePaper.approve) and raises
        if not r_.get('ok'): return r_
        try:
            G_=_gov_load(); c_=(G_.get('pending') or {}).get(k_); same_=_gov_is(c_,p_)
            if same_: _gov_close(G_,k_,c_,True,None,None,time.time()); _gov_save(G_); return dict(r_,recorded=True)
        except Exception:
            _one_undo(P_,was_); raise
        _one_undo(P_,was_)
        return dict(ok=False,code='gone',undone=True,error='הבקשה בוטלה בזמן ההפעלה; האישור לא נרשם')
ARX={'a':None,'t':0,'busy':False}; DVX={'v':None,'t':0}
def arena():
    if ARX['a'] is None: ARX['a']=ARN.Arena(HOME,log=lambda *a: log(*a))
    return ARX['a']
def arena_book_status(need_days=60):
    """V0.03 (9.9.19.6): the CEX.IO order book as an arena filter needs years of recordings to be judged; today the bot holds days.
    Said with the count, and the filter waits until the recordings reach need_days."""
    try: days_=sorted({f_[:10] for f_ in os.listdir(f'{HOME}/data/record') if f_[:4].isdigit() and 'book10s' in f_})
    except Exception: days_=[]
    return dict(days=len(days_),need=need_days,ready=len(days_)>=need_days,status=('מוכן' if len(days_)>=need_days else f'לא מספיק היסטוריה: {len(days_)} ימי הקלטה של ספר הפקודות מתוך {need_days}'))
def arena_job():
    """9.9.18: the arena, once an hour on the hourly bars: the judge, the meta account, the plans; breeding once a day."""
    if ARX['busy'] or not ES('arena') or FRZ('arena'): return
    h_=BHX.get('h')
    if h_ is None or len(h_)<24*400: return
    ARX['busy']=True
    try:
        d_=time.strftime('%Y-%m-%d',time.gmtime())
        if ARX.get('xday')!=d_:                              # 9.9.19: the series that are not the price, read once a day
            import arenadata as ADT
            ARX['extra'],ARX['xnotes']=ADT.load(HOME); ARX['xday']=d_; log('arena data',sorted(ARX['extra']),'missing' if ARX['xnotes'] else '',ARX['xnotes'] or '')
        t0=time.time(); o_=arena().step(h_.iloc[:-1],extra=ARX.get('extra')); ARX['t']=time.time()
        if o_.get('bred'): log('arena',o_['gen'],'generation,',o_['tested'],'accounts tried, bar t',o_['t_required'],'champions',len(o_['champions']),'meta',o_['meta']['pos_now'],round(time.time()-t0,1),'s')
        new_=[r_['text'] for r_ in o_['champions'] if r_['id'] not in set(arena().st.get('told') or [])]
        if new_: arena().st['told']=sorted(set((arena().st.get('told') or [])+[r_['id'] for r_ in o_['champions']])); arena().save(); tg('🏟 הזירה: אלוף חדש עבר את השופט: '+'; '.join(new_[:3]))
    except Exception: log('arena',traceback.format_exc()[-400:])
    finally: ARX['busy']=False
MTX={'c':None,'m':None,'busy':False,'t':0}
def multi_job():
    """9.9.20: several coins, several tracks, on paper (coins.py, multi.py). In its own thread, once an hour: first the missing history
    files (public, resumable), then every track over the whole history, the judge, and one more hour of the live record."""
    if MTX['busy'] or not ES('multi') or FRZ('multi'): return
    MTX['busy']=True
    try:
        import coins as CNZ, multi as MLT
        mc_=conf.get('multi') or {}
        if MTX['c'] is None: MTX['c']=CNZ.Coins(HOME,log=lambda *a: log(*a),universe=mc_.get('symbols') or None); MTX['m']=MLT.Multi(HOME,log=lambda *a: log(*a))
        t0=time.time(); got_=0
        for _ in range(40):                                  # a first run fetches a few thousand small files; later runs one or two
            HLT.research_checkpoint()                        # V0.11 F3 fix round (FB-13)
            r_=MTX['c'].step(120); got_+=r_['got']
            if not r_['got'] or not r_['left'] or time.time()-t0>1500: break
        C_,F_=MTX['c'].panel(); P_={k_:float(mc_[k_]) for k_ in ('paper_usd','fee_perp','fee_spot','slip','min_order_usd') if mc_.get(k_) is not None}
        HLT.research_checkpoint()
        o_=MTX['m'].step(C_,F_,P_,progress=MTX['c'].view()); MTX['t']=time.time()
        if got_ or not o_.get('ready'): log('multi','files',got_,'ready',o_.get('ready'),o_.get('why') or o_.get('passed'),round(time.time()-t0,1),'s')
        new_=[x_ for x_ in (o_.get('passed') or []) if x_ not in (MTX['m'].st.get('told') or [])]
        if new_: MTX['m'].st['told']=sorted(set((MTX['m'].st.get('told') or [])+new_)); MTX['m'].save(); tg('🧭 מסלולי המטבעות (נייר): עבר את השופט: '+', '.join(new_))
    except Exception: log('multi',traceback.format_exc()[-400:])
    finally: MTX['busy']=False
def multi_view():
    return MTX['m'].view() if MTX['m'] is not None else dict(ready=False,why='עדיין לא רץ (פעם בשעה)' if ES('multi') else 'כבוי בהגדרות (engine_safety.multi)')
SPX={'s':None,'busy':False,'day':None,'reg':None,'fut':None,'ideas':None,'exec':None,'ax':None,'pit':None,'mut':None}
def super_bars():
    """candles from one minute to one day for the grid: minutes of the last three years, hours and days of the whole history"""
    b_={}; mm_=CUR.get('m')
    if mm_ is not None and len(mm_)>5000:
        c_=mm_['close'].iloc[-1100*1440:]; c_=c_.set_axis(c_.index.tz_localize(None)) if c_.index.tz is not None else c_
        b_[1]=c_; b_[5]=c_.resample('5min').last().dropna(); b_[15]=c_.resample('15min').last().dropna()
    h_=BHX.get('h')
    if h_ is not None and len(h_)>3000:
        c_=h_['close'].iloc[:-1]; c_=c_.set_axis(c_.index.tz_localize(None)) if c_.index.tz is not None else c_
        b_[60]=c_; b_[240]=c_.resample('4h').last().dropna(); b_[1440]=c_.resample('1D').last().dropna()
    return b_
def futx():
    if SPX['fut'] is None:
        import futx as FTX
        fc_=conf.get('futures_test') or {}; SPX['fut']=FTX.Fut(HOME,{k_:fc_[k_] for k_ in ('base','max_order_usd','max_gross_usd','max_orders','account_usd','min_change_usd') if fc_.get(k_) is not None},log=lambda *a: log(*a))
    return SPX['fut']
def ideas_ctx():
    """what the call for new ideas tells the model beside the arena's vocabulary: the paper arena's own results only, nothing of the account (V0.11 second fix round
    FIND, S2D-D0: a function of its own, so the test that compares accounts of three sizes builds the very body that is sent)"""
    ao_=arena().out or {}; return dict(market=ao_.get('market'),lessons=ao_.get('lessons'),top=[x_['text'] for x_ in (ao_.get('profit') or [])[:8]],kinds=ao_.get('kinds'))
def super_job():
    """9.9.22: the engine above the studies and what feeds it, in its own thread. Every hour: the test network (when the user turned it
    on). Once a day: the cards, the forecasts at every horizon, the grid (once a week), what was known then, the cost of an order from
    the recordings, the state of the market against its own past, the arena's accounts on every coin, and the ideas of the model."""
    if SPX['busy'] or not ES('super'): return
    SPX['busy']=True
    try:
        fc_=conf.get('futures_test') or {}
        if fc_.get('enabled') and MTX['m'] is not None and MTX['m'].targets and not FRZ('futx'):      # V0.06: frozen by default
            r_=futx().run(MTX['m'].targets,MTX['m'].prices,enabled=True)
            if r_.get('sent') or r_.get('rejected') or r_.get('why'): log('futures test','sent',len(r_.get('sent') or []),'rejected',len(r_.get('rejected') or []),r_.get('why') or '')
        d_=time.strftime('%Y-%m-%d',time.gmtime())
        if SPX['day']==d_: return
        import superaudit as SUA, pit as PIT, execmodel as EXM, regime as RGX, arenax as ARXC, ideas as IDS, arena as ARN_
        if SPX['s'] is None: SPX['s']=SUA.Super(HOME,log=lambda *a: log(*a)); SPX['reg']=RGX.Regime(HOME); SPX['ideas']=IDS.Ideas(HOME,log=lambda *a: log(*a))
        t0=time.time()
        def part(name,fn):
            HLT.research_checkpoint()                        # V0.11 F3 fix round (FB-13): one part at a time, never beside the money step
            try: return fn()
            except Exception: log('super',name,traceback.format_exc()[-300:]); return dict(ok=False,error=name+' נכשל, ראה יומן')
        try: rs_=json.load(open(f'{HOME}/app/research.json',encoding='utf-8'))
        except Exception: rs_={}
        part('audit',lambda: SPX['s'].run(super_bars(),rs_,LP.FAM,consensus_log().read(),px_at_m,dict(vault_days=int((conf.get('replay') or {}).get('vault_days') or 365))))
        if ES('autoresearch'):
            for q_ in SPX['s'].questions(): part('question',lambda: research().add('super',q_['text'][:80],q_['text']))
        ex_=ARX.get('extra') or {}
        if ex_: part('pit',lambda: PIT.snapshot(HOME,ex_))
        SPX['pit']=part('pit view',lambda: PIT.revisions(HOME)); SPX['exec']=part('exec',lambda: EXM.build(HOME))
        h_=BHX.get('h'); C_=MTX['c'].panel()[0] if MTX['c'] is not None else None
        if h_ is not None and len(h_)>24*400:
            hc_=h_['close'].iloc[:-1]; hc_=hc_.set_axis(hc_.index.tz_localize(None)) if hc_.index.tz is not None else hc_
            ro_=part('regime',lambda: SPX['reg'].step(hc_,C_ if C_ is not None and len(C_) else None))
            if ro_ and ro_.get('unusual') and SPX.get('reg_told')!=ro_.get('day'): SPX['reg_told']=ro_.get('day'); tg('🌡 מצב שוק חריג: '+', '.join(m_['he'] for m_ in ro_['measures'] if m_['far'])+'. אזהרה בלבד; שום פוזיציה לא משתנה.')
        if not FRZ('arena') and MTX['c'] is not None and arena().st.get('pop'):
            fr_={}
            for s_ in MTX['c'].universe:
                k_=MTX['c']._read(s_,'1h')
                if len(k_)>=24*500: fr_[s_]=ARXC.coin_frame(k_)
            SPX['ax']=part('arena on coins',lambda: ARXC.run(fr_,arena().st['pop'],int(arena().st.get('tested') or 0)))
        I_=SPX['ideas']
        if I_.due() and ES('arena') and not FRZ('arena') and not FRZ('ideas'):
            r_=part('ideas',lambda: I_.ask(ARN_.GRID['compose'],ideas_ctx()))
            got_=I_.take()
            if got_: arena().inject(got_); log('ideas',len(got_),'accounts handed to the arena')
        SPX['day']=d_; log('super done',round(time.time()-t0,1),'s')
    except Exception: log('super',traceback.format_exc()[-400:])
    finally: SPX['busy']=False
def super_view():
    if not ES('super'): return dict(ok=False,why='כבוי בהגדרות (engine_safety.super)')
    if SPX['mut'] is None:
        try: SPX['mut']=json.load(open(f'{HOME}/app/mutation_report.json',encoding='utf-8'))
        except Exception: SPX['mut']={}
    fc_=conf.get('futures_test') or {}
    return dict(ok=SPX['s'] is not None,audit=SPX['s'].view() if SPX['s'] is not None else None,pit=SPX['pit'],execmodel=SPX['exec'],regime=SPX['reg'].view() if SPX['reg'] is not None else None,arena_coins=SPX['ax'],
                ideas=SPX['ideas'].view() if SPX['ideas'] is not None else None,futures=futx().view(bool(fc_.get('enabled'))),mutation=SPX['mut'],why=None if SPX['s'] is not None else 'עדיין לא רץ (פעם ביום)')
RPX={'r':None,'busy':False,'t':0}
def replay():
    if RPX['r'] is None:
        import replay as RPL
        RPX['r']=RPL.Replay(HOME,log=lambda *a: log(*a),version=PKG.replace('BTC_Bot_Live_v','').replace('.zip',''))
        try: RPX['r'].trials=TRL      # V0.06: its vault openings are counted
        except Exception: pass
    return RPX['r']
def replay_inputs():
    h_=BHX.get('h'); h_=h_.iloc[:-1] if h_ is not None and len(h_)>24*500 else None
    C_=F_=None
    if MTX['c'] is not None:
        C_,F_=MTX['c'].panel()
        if not len(C_) or len(C_)<24*700: C_=F_=None
    mc_=conf.get('multi') or {}; MP_={k_:float(mc_[k_]) for k_ in ('paper_usd','fee_perp','fee_spot','slip','min_order_usd') if mc_.get(k_) is not None}
    return h_,ARX.get('extra'),C_,F_,MP_
def replay_job():
    """9.9.21: the time machine (replay.py), in its own thread once an hour: the gates and the walk of the coin tracks once a day, and
    the arena replayed over the history for a few minutes each hour until it reaches the vault."""
    if RPX['busy'] or not ES('replay'): return
    RPX['busy']=True
    try:
        h_,ex_,C_,F_,MP_=replay_inputs(); rc_=conf.get('replay') or {}; P_={k_:rc_[k_] for k_ in ('start','vault_days','budget_s') if rc_.get(k_) is not None}
        # V0.11 (S0-19, engine_safety.replay_follows_freeze): the frozen arena (freeze.arena, the default) is not replayed here either. V0.10 froze
        # arena_job but this second driver of the same code still stepped a full Arena day by day for budget_s (600 s) every hour, and gate_arena
        # daily, beside the money path on a 4 GB PC. With no hourly bars Replay.step skips both; with nothing else to do (the coins are frozen
        # too) the hour is skipped (the replay page keeps its last saved state; a vault opening is still a separate click)
        if ES('replay_follows_freeze',True) and FRZ('arena'):
            h_=None
            if C_ is None: return
        ms_=MTX['m'].st if MTX['m'] is not None else {}
        o_=replay().step(h_,ex_,C_,F_,P_,MP_,live=ms_.get('live'),live_var=ms_.get('live_var')); RPX['t']=time.time(); pr_=o_.get('arena_progress') or {}
        if pr_.get('stepped'): log('replay','arena days',pr_.get('stepped'),'left',pr_.get('left'),'to',pr_.get('last'),pr_.get('secs'),'s','gates failed',o_.get('gates_failed'))
        if o_.get('gates_failed') and replay().st.get('told_gate')!=str(o_['gates_failed']): replay().st['told_gate']=str(o_['gates_failed']); replay().save(); tg('⚠ מכונת הזמן: חלק נכשל בבדיקת ההצצה לעתיד: '+', '.join(o_['gates_failed']))
    except Exception: log('replay',traceback.format_exc()[-400:])
    finally: RPX['busy']=False
# V0.11 stage 1, batch F3 (FB-13, jobs.research_gate): the four hourly research threads start when no money step runs, and are counted as research
arena_job,multi_job,super_job,replay_job=(HLT.research_thread(n_,f_) for n_,f_ in (('arena',arena_job),('multi',multi_job),('super',super_job),('replay',replay_job)))
def replay_view():
    if not ES('replay'): return dict(ok=False,why='כבוי בהגדרות (engine_safety.replay)')
    return replay().out or replay().view()
def diversity_view():
    """9.9.18: which accounts are really different, from the hourly values the paper accounts write (diversity.py); cached 15 minutes."""
    if DVX['v'] is not None and time.time()-DVX['t']<900: return DVX['v']
    fr=[]
    for f_,cols_ in (('history_v7.csv',('v7','v6','v3','d','hold')),('history_v5.csv',('v5','v4')),('history_controls.csv',('v7s','v6c')),('history_v7n.csv',('v7n',)),('history_v7ns.csv',('v7ns',)),('history_v7v.csv',('v7v',))):
        try:
            x_=pd.read_csv(f'{HOME}/state/{f_}'); x_.index=pd.to_datetime(x_['t'],utc=True); fr.append(x_[[c_ for c_ in cols_ if c_ in x_.columns]])
        except Exception: continue
    if not fr: return dict(ok=False,why='אין עדיין היסטוריה של חשבונות הנייר')
    V_=pd.concat([f_[~f_.index.duplicated(keep='last')] for f_ in fr],axis=1).sort_index().resample('1h').last()
    DVX['v']=DIV.analyze(V_,'v7',{k_:LOOP.meta(k_).get('label',k_) for k_ in V_.columns}); DVX['t']=time.time(); return DVX['v']
TPX={'t':None}
def tradeplan_now(note=False):
    """9.9.17: the account's next steps side by side, with their cost and their conflicts (tradeplan.py). On paper."""
    if LVB is None or not LVB.status: return None
    p_=TPL.plan(LVB.status,fee=harvest_fee())
    if note:
        if TPX['t'] is None: TPX['t']=TPL.Tally(HOME)
        TPX['t'].note(time.strftime('%Y-%m-%d',time.gmtime()),p_)
    return p_
def v7lab_run():
    """9.9.17: the pre-registered upgrade tests of V7's core target (v7lab.py) on the history the engine holds; kept in state/v7lab.json."""
    pr=CUR.get('pr'); d=pr['d']; ok_=(d.index+pd.Timedelta(days=1))<=pd.Timestamp.now(tz='UTC'); idx=d.index[ok_]
    r_=VLB.study(pr['rule'].reindex(idx),pr['ml'].reindex(idx),pr['q'].reindex(idx),d.close[ok_]); wjson(f'{HOME}/state/v7lab.json',jclean(r_)); return r_
def margin_auto():
    """9.9.19: paper margin accounts start at once; inside the envelope, at level 2 with margin allowed, the ladder moves a ready one to
    real money and later to full size (margin.MarginBot.auto_live). An account still in 'read' is moved to paper (nothing real)."""
    out_=[]
    for n_,mb_ in list(MARG.items()):
        try:
            if mb_.st.get('stage')=='read' and ES('margin_paper_auto'): mb_.set_stage('paper'); out_.append((n_,'paper'))
            E_=LOOP.st.get('envelope') or {}
            if LOOP.level()>=2 and 'margin' in (E_.get('allowed') or []):
                r_=mb_.auto_live()
                if r_.get('action') in ('live','full','failed'): out_.append((n_,r_['action'])); log('margin auto',n_,r_)
                with LOOP.lock: LOOP.st['decisions'].append(dict(t=time.strftime('%Y-%m-%d %H:%M'),family='v7m_half',account=n_,action='margin_'+str(r_.get('action')),done=r_.get('action') in ('live','full'),text=('חסר: '+', '.join((r_.get('missing') or [])[:4])) if r_.get('missing') else str(r_.get('why') or ''))); LOOP.st['decisions']=LOOP.st['decisions'][-300:]
        except Exception: log('margin auto',n_,traceback.format_exc()[-200:])
    return out_
def margin_prepare():
    """9.9.18: when the account's key works for margin and no margin account exists yet, one is made (stage: reading only) with that key,
    so V7's short has a real route ready. Opening a real short stays behind the margin account's own locks and phrase (margin.py)."""
    if LVB is None or not (LVB.st.get('margin_find') or {}).get('ok') or any(a_['kind']=='margin' for a_ in ACM.list()): return None
    k_=LVB.keys()
    if not (k_.get('margin_key') and k_.get('margin_secret')): return None
    r_=ACM.add('margin',"מרג'ין: השורט של V7",'margin')
    if not r_.get('ok'): return r_
    build_accounts(start=True); mb_=MARG.get('margin')
    if mb_ is not None:
        mb_.save_keys(k_['margin_key'],k_['margin_secret']); mb_.set_stage('paper')      # 9.9.19: paper at once, so it starts to learn
    m_="מרג'ין: נוצר חשבון מרג'ין עם המפתח הקיים, והוא רץ על נייר (השורט של V7, בעלויות של CEX.IO). "+("כשהרשומה על נייר טובה והמנעולים פתוחים הוא יגיד שהוא מוכן; המעבר לכסף אמיתי הוא הלחיצה שלך (V0.11)." if mb_ is not None and mb_.safe('auto_down_only',True) else "הוא יעבור לכסף אמיתי לבד כשהרשומה על נייר טובה, המנעולים פתוחים, ונתת אישור מראש.")+" מה שחסר מופיע בדף המרג'ין."      # V0.11 (RISK-2)
    log('margin account prepared'); tg(m_); return dict(ok=True,text=m_)
def research():
    if RSX['r'] is None: RSX['r']=ARS.Research(HOME,log=lambda *a: log(*a))
    return RSX['r']
def exec_study():
    """9.9.14 (execution learning, paper only): the waiting-time study on V7's own target changes, with the account's real fills beside it."""
    m_=CUR.get('m'); fm_=(LVB.fee_model() if LVB else None) or {}
    # 9.9.18: V7's target changes over the WHOLE history. The live V7 account (r7) starts at the install day, so on the real install the study
    # found "0 target changes" and never ran (found in the export; the same mistake the loop seed had until 9.9.16).
    vf_=rt7_frame(); r7_=dict(days=pd.DataFrame(dict(target=vf_['target']/100.),index=vf_.index)) if vf_ is not None and len(vf_)>400 else CUR.get('r7')
    nz_=lambda *v: next((float(x) for x in v if x is not None),None)              # V0.02: a measured 0 is a fee, not a missing one
    mk_=nz_(fm_.get('maker'),fm_.get('rate'),.0015); tk_=nz_(fm_.get('taker'),fm_.get('rate'),.0025)
    r_=dict(XL.study(m_,XL.events_from_v7(r7_['days']),maker=min(mk_,tk_),taker=tk_),times=XL.TIMES)          # V0.11 FINB (OWN-1): the times of these events (the engine's own)
    r_['reality']=XL.reality((LVB.st.get('orders') if LVB else None) or {}); r_['fill_share']=XL.fill_share(HOME)
    if r_.get('ok'): r_['fill_share']['model_pct']=r_['test']['m15']['maker_pct']
    try: r_['auto']=exec_apply(r_)
    except Exception: log('exec auto',traceback.format_exc()[-300:])
    XL.save(HOME,jclean(r_)); return r_
EXEC_H=dict(now=0.,m15=.25,h1=1.,h4=4.,h24=24.)
def exec_apply(r_):
    """9.9.17 (the user's decision 3): the waiting time is changed by the bot itself when the study's choice is cheaper than the current
    one by t <= -2 on the events it had not seen, and goes back when the real fills since then cost more than before (at least 20 new
    fills, more than 2 basis points worse). Not while limit-only mode is on (there the user chose never to go at once).
    V0.11 FINB (OWN-1, the owner's decision; engine_safety.exec_propose, on): the study changes nothing by itself, its choice is a proposal (exec_prop); off = as before,
    with the corrected times, and never a value the owner approved."""
    if not ES('exec_auto') or LVB is None or not r_.get('ok'): return None
    if ES('exec_propose',True): p_=exec_prop(r_); return dict(action='proposed',hours=p_['to']) if p_ else dict(action='none',why='אין מה להציע')
    if (LVB.st.get('exec_auto') or {}).get('by')=='owner': return dict(action='none',why='ההמתנה עכשיו אושרה על ידך')
    ch_=r_.get('chosen') or {}; a_=LVB.st.get('exec_auto'); real_=r_.get('reality') or {}; nf_=int(real_.get('core_n') or 0); cur_=LVB._wait_h()
    if a_ and a_.get('base_bp') is not None and real_.get('core_mean_bp') is not None and nf_-int(a_.get('fills0') or 0)>=20 and float(real_['core_mean_bp'])>float(a_['base_bp'])+2:
        LVB.clear_exec_auto(f"המילויים האמיתיים מאז השינוי עלו {real_['core_mean_bp']} נקודות בסיס, מול {a_['base_bp']} לפניו"); return dict(action='reverted')
    if LVB.st.get('limit_only'): return dict(action='none',why='מצב לימיט בלבד פעיל')
    h_=EXEC_H.get(ch_.get('policy'))
    if h_ is None or ch_.get('t') is None or float(ch_['t'])>-2 or abs(h_-cur_)<1e-9: return dict(action='none',why='אין מדיניות זולה יותר במובהק')
    LVB.set_exec_auto(h_,f"{ch_.get('label')}: זולה ב-{-float(ch_['vs_h4_bp']):.1f} נקודות בסיס לפקודה על אירועים שלא נראו (t={ch_['t']})",base_bp=real_.get('core_mean_bp'),fills=nf_,study=XL.TIMES)
    return dict(action='set',hours=h_)
def exec_prop(x_=None,waiting=False):
    """V0.11 FINB (OWN-1, engine_safety.exec_propose): what the execution study proposes for the wait of a limit, or None: dict(now, to, base, back, ...). A choice cheaper than 4
    hours by t <= -2 on the events it had not seen; or, when a value of the study is in force, the way back to the setting: the study's own choice is the setting again,
    or 20 real fills since cost over 2 basis points more. Only a study with the engine's own times counts (XL.TIMES). x_: the study (default: the kept one). waiting:
    also while a request for it waits its 24 hours (it is checked again when it comes due)"""
    b_=ACCTS.get('main') or LVB
    if not ES('exec_propose',True) or not ES('exec_auto') or b_ is None or not b_.safe('exec_auto',True) or b_.st.get('limit_only'): return None
    if not waiting and (_gov_load().get('pending') or {}).get('exec_wait:main'): return None
    x_=(XL.load(HOME) or {}) if x_ is None else x_
    if not x_.get('ok') or x_.get('times')!=XL.TIMES: return None
    ch_=x_.get('chosen') or {}; now_=b_._wait_h(); base_=b_.wait_cfg_h(); a_=b_.st.get('exec_auto') or {}; h_=EXEC_H.get(ch_.get('policy')); re_=x_.get('reality') or {}; nf_=int(re_.get('core_n') or 0)
    o_=dict(now=now_,base=base_,label=ch_.get('label'),n=ch_.get('n'),bp=ch_.get('vs_h4_bp'),t=ch_.get('t'),events=x_.get('n'),since=x_.get('since'),until=x_.get('until'),made=x_.get('made'),base_bp=re_.get('core_mean_bp'),fills=nf_)
    if a_ and abs(now_-base_)>1e-9:
        if a_.get('base_bp') is not None and re_.get('core_mean_bp') is not None and nf_-int(a_.get('fills0') or 0)>=20 and float(re_['core_mean_bp'])>float(a_['base_bp'])+2: return dict(o_,to=base_,back='fills',was_bp=a_['base_bp'])
        if h_ is not None and abs(h_-base_)<1e-9: return dict(o_,to=base_,back='study')
    if h_ is None or ch_.get('t') is None or float(ch_['t'])>-2 or abs(h_-now_)<1e-9: return None
    return dict(o_,to=h_,back=None)
def _gov_exec_wait_apply(k_,p_):
    """the owner's yes to a proposal of the execution study (at once for a shorter wait, after the 24 hours for a longer one): checked again now"""
    a_=p_.get('args') or {}; b_=ACCTS.get('main') or LVB; x_=exec_prop(waiting=True)
    if b_ is None or x_ is None or abs(float(x_['to'])-float(a_.get('hours')))>1e-9: return dict(ok=False,code='gone',error='מחקר הביצוע כבר לא מציע את זמן ההמתנה הזה, ולכן הוא לא שונה')
    if x_['back']: return dict(b_.clear_exec_auto('אישרת את ההצעה לחזור'),hours=x_['to'])
    return b_.set_exec_auto(x_['to'],f"אישרת את ההצעה של מחקר הביצוע (זולה ב-{-float(x_['bp']):.1f} נקודות בסיס מ-4 שעות, t={x_['t']}, {x_['n']} שינויי יעד)",base_bp=x_['base_bp'],fills=x_['fills'],study=XL.TIMES,by='owner')
def exec_mode():
    """what the execution study may do with the wait of a limit now: 'propose', 'auto' (the bot sets it by itself, exec_propose off) or 'off' (exec_auto off). The study's card
    (exec_view) and the rows of the fixed numbers (constants.view) say it from here (V0.11 FINB, OWN-1, second fix round)"""
    b_=ACCTS.get('main') or LVB
    return 'off' if not ES('exec_auto') or (b_ is not None and not b_.safe('exec_auto',True)) else 'propose' if ES('exec_propose',True) else 'auto'
def exec_view():
    """the execution study for the pages, with the wait of a limit now, who set it and what the study may do about it (V0.11 FINB, OWN-1)"""
    X_=XL.load(HOME); b_=ACCTS.get('main') or LVB
    if X_ and X_.get('ok') and X_.get('times')!=XL.TIMES: X_=dict(ok=False,why='המחקר הקודם מדד כל פקודה יום אחרי הרגע שבו V7 סוחר, ולכן התוצאה שלו לא מוצגת. הוא ירוץ מחדש, בזמן הנכון, בריצה היומית הקרובה.')
    if b_ is None: return X_
    a_=b_.st.get('exec_auto') or {}; now_=b_._wait_h(); p_=exec_prop(); p_=p_ if p_ and PRP.build(dict(now=time.time(),exec=p_),PRP.load(PROPP)) else None; w_=(_gov_load().get('pending') or {}).get('exec_wait:main')
    t_=f"ההמתנה של פקודת לימיט עכשיו: {now_:g} שעות ("+(('באישור שלך' if a_.get('by')=='owner' else 'נקבעה לפי המחקר')+f"; ההגדרה: {b_.wait_cfg_h():g}" if a_ and abs(now_-b_.wait_cfg_h())>1e-9 else 'ההגדרה שלך')+'). '
    m_=exec_mode()
    t_+=('המחקר לא משנה אותה ולא מציע (exec_auto כבוי).' if m_=='off' else
         'הבוט משנה אותה לבד כשהמחקר מוצא המתנה זולה יותר במובהק (exec_propose כבוי).' if m_=='auto' else
         'המחקר לא משנה אותה לבד: כשהוא מוצא המתנה זולה יותר במובהק, או כשכדאי לחזור להגדרה, זו הצעה שמחכה לתשובה שלך בדף הכללים. המתנה ארוכה יותר נכנסת לתוקף 24 שעות אחרי האישור, קצרה יותר מיד.')
    if p_: t_+=f" הצעה פתוחה עכשיו: מ-{p_['now']:g} ל-{p_['to']:g} שעות."
    if w_: t_+=f" {w_.get('he')}: אישרת, נכנס לתוקף ב-{w_.get('at_s')} UTC."
    return dict(X_ or dict(ok=False),wait=dict(now=now_,base=b_.wait_cfg_h(),by=a_.get('by') if a_ else None,he=t_))
def research_daily(v,day):
    """9.9.14 (the last track): the bot's own questions, one answered a day (autoresearch.py), one summary a week."""
    if not ES('autoresearch'): return None
    R_=research(); src_={}
    src_['misses']=[dict(family=k_,label=x_.get('label'),why=x_.get('why')) for k_,x_ in v.items() if x_.get('verdict')=='פספוס לחקירה' and not k_.startswith('fx_')]
    try: src_['passed_ideas']=[dict(id=i_['id'],text=i_.get('text')) for i_ in fac().st['ideas'].values() if i_.get('state') in ('paper','candidate','experiment')]
    except Exception: pass
    try: src_['record']=consensus_log().record()
    except Exception: pass
    try:                                                   # 9.9.17: once a day, with no key by hand: does the key the account has work for margin
        if LVB is not None and ES('margin_find') and (LVB.st.get('margin_find') or {}).get('t','')[:10]!=time.strftime('%Y-%m-%d',time.gmtime()): LVB.find_margin_key()
        margin_prepare(); margin_auto()
    except Exception: log('margin key',traceback.format_exc()[-200:])
    src_['degraded']=[dict(family=k_,label=LOOP.meta(k_).get('label'),why=f"CUSUM מעל {c_.get('h')}") for k_,c_ in (LOOP.st.get('decay') or {}).items() if c_.get('alarm')]
    ex_=XL.load(HOME) or {}; src_['exec']=dict(last=(ex_.get('made') or None) if ex_.get('times')==XL.TIMES else None,fills=sum(1 for o_ in ((LVB.st.get('orders') if LVB else None) or {}).values() if float(o_.get('filled') or 0)>0))
    R_.collect(src_)
    def h_miss(it):
        f_=it['data']['family']; s_=(LOOP.st['verdicts'].get(f_) or {}).get('start'); vb_=(LOOP.st['verdicts'].get(f_) or {}).get('vs_bench') or {}
        if not s_: return dict(verdict='ממתין',text=f"אין שחזור למשפחה הזו; חי: t={vb_.get('t')} על {vb_.get('n')} ימים. נבדק שוב בעוד 28 ימים חיים",again_in_days=28)
        if s_.get('t') is not None and s_['t']>=2: return dict(verdict='שווה מבחן שנרשם מראש',text=f"גם בשנה שלפני התקופה החיה המשפחה הקדימה את V7 (t={s_['t']} על {s_['days']} ימים, {s_.get('gap_pts')} נקודות)",data=s_)
        return dict(verdict='כנראה התקופה',text=f"בשנה שלפני התקופה החיה המשפחה לא הקדימה את V7 (t={s_.get('t')} על {s_.get('days')} ימים, {s_.get('gap_pts')} נקודות): ההובלה החיה לא נמצאת בהיסטוריה",data=s_)
    def h_nb(it):
        i_=fac().st['ideas'].get(it['data']['id'])
        if not i_: return dict(verdict='נסגר',text='הרעיון כבר לא במפעל')
        n_=0
        for nb_ in FAC.neighbours(i_['template'],i_['params']):
            r_=fac().add(i_['template'],dict(nb_),'מחקר עצמי: שכן של '+str(i_['id']),.4,by='research'); n_+=int(bool(r_.get('ok')) and not r_.get('existed'))
        return dict(verdict='נוספו לתור המפעל',text=f'{n_} שכנים חדשים של הרעיון נוספו לתור הבדיקות של המפעל (רעיון אחד נבדק ביום)')
    def h_exec(it):
        r_=exec_study()
        if not r_.get('ok'): return dict(verdict='ממתין',text=r_.get('why'),again_in_days=30)
        fs_=r_.get('fill_share') or {}
        return dict(verdict='הושלם',text=r_['text']+(f" בדיקת המודל מול החשבון: {fs_.get('pct')}% מפקודות הלימיט של הליבה התמלאו ({fs_.get('filled')} מתוך {fs_.get('n')}), והמודל נותן {fs_.get('model_pct')}%." if fs_.get('n') else ''),data=r_.get('chosen'))
    def h_part(it): return dict(verdict='נרשם',text='החלק הזה מקבל משקל גבוה יותר ב"החלטה האחת" על נייר; שום כלל אחר לא משתנה')
    def h_deg(it):
        rc_=_route_check('harvest') if it['data'].get('family') in ('hv_shadow','hv_real') else None
        return dict(verdict='לידיעתך',text='המשפחה נחלשה מול מה שהמבחן שלה הבטיח.'+(f" מבחן המסלול היום: {'מחזיק' if (rc_ or {}).get('ok') else 'לא מחזיק'} ({(rc_ or {}).get('why') or ''})" if rc_ is not None else ''))
    def h_v7lab(it):
        r_=v7lab_run()
        if not r_.get('ok'): return dict(verdict='ממתין',text=r_.get('why'),again_in_days=30)
        ps_=r_.get('passed') or []; sm_=r_.get('small') or {}
        tx_=('עברו את השער: '+', '.join(r_['rows'][k_]['label'] for k_ in ps_)+'. הם נכנסים למבחן קדימה על נייר.') if ps_ else 'אף שדרוג של יעד הליבה לא עבר את השער שנקבע מראש.'
        return dict(verdict='הושלם',text=tx_+(' כלל העיגול לחשבון קטן: '+('יש חלופה טובה יותר ('+str(sm_.get('best'))+')' if sm_.get('passed') else 'הכלל של היום נשאר.')),data=dict(passed=ps_))
    def h_plan(it):
        v_=TPX['t'].view()['last30'] if TPX['t'] is not None else {}
        return dict(verdict='לידיעתך',text=f"ב-{v_.get('days')} הימים האחרונים: התנגשות בין חלקי החשבון ב-{v_.get('conflict_pct')}% מהנרות ({v_.get('opposite')} פעמים קנייה מול מכירה, {v_.get('short_of_cash')} פעמים חסר מזומן), עלות מוערכת {v_.get('waste_usd')}$")
    try:                                                   # 9.9.17: the two new kinds of question
        lv_=json.load(open(f'{HOME}/state/v7lab.json',encoding='utf-8')).get('until') if os.path.exists(f'{HOME}/state/v7lab.json') else None
        if lv_ is None or (pd.Timestamp(day)-pd.Timestamp(lv_)).days>=90: R_.add('v7lab',day,'שדרוגים של יעד הליבה של V7: צעדים עדינים, גודל לפי תנודתיות, כלל העיגול לחשבון קטן')
        v30_=TPX['t'].view()['last30'] if TPX['t'] is not None else None
        if v30_ and v30_.get('bars',0)>=500 and (v30_.get('conflict_pct') or 0)>=2: R_.add('plan',day[:7],'התנגשויות בין חלקי החשבון חוזרות: האם מתכנן אחד היה חוסך')
        R_.save()
    except Exception: log('research sources',traceback.format_exc()[-200:])
    row_=R_.run_one(dict(miss=h_miss,neighbours=h_nb,exec=h_exec,part_edge=h_part,degraded=h_deg,v7lab=h_v7lab,plan=h_plan))
    try:
        dg_=R_.digest()
        if dg_: tg(dg_)
    except Exception: pass
    return row_
def consensus_now(force=False):
    if not ES('consensus'): return None
    if force or CNB['board'] is None or time.time()-CNB['t']>300:
        vp_=None
        try: vp_=round(float((CUR.get('pr') or {})['vol'].dropna().iloc[-1])*100,3)
        except Exception: pass
        CNB['board']=CNS.build(consensus_sources(),px=float(S.get('price') or 0) or None,vol_pct=vp_); CNB['t']=time.time()
    return CNB['board']
def consensus_log():
    if CNB['log'] is None: CNB['log']=CNS.Log(HOME)
    return CNB['log']
def consensus_daily(day):
    """Once a day (and again the same day only when a contradiction appeared): the board is written down, and older rows are graded."""
    b_=consensus_now(True)
    if not b_: return
    def price_at(ts_):
        m_=CUR.get('m'); i_=int(m_.index.searchsorted(pd.Timestamp(ts_,unit='s',tz='UTC')))
        return float(m_.close.iloc[i_]) if i_<len(m_) else None
    L_=consensus_log(); a_=L_.add(b_,day); g_=L_.grade(price_at)
    if b_.get('contradictions') and a_: log('consensus: contradiction',' | '.join(c_['text'] for c_ in b_['contradictions'])[:300])
    return dict(added=a_,graded=g_)
def consensus_view():
    b_=consensus_now()
    try: rec_=consensus_log().record(); n_=len(consensus_log().read())
    except Exception: rec_=[]; n_=0
    return dict(board=b_,record=rec_,days=n_,move_pct=CNS.MOVE*100,margin_pct=CNS.MARGIN*100)
def _lwhy(ex,k_,e_):
    """V0.11 stage 1 (FB-9): the cause of a page part that failed to build, for the page (engine_safety.panels_truth)"""
    if ES('panels_truth',True): ex.setdefault('_why',{})[k_]=f'{HLT.Heavy.cause(e_)} ({type(e_).__name__}: {str(e_)[:100]})'
def learning_view():
    """V0.11 stage 1 (FB-9, engine_safety.panels_truth): a part that raised is still None for the page, and its cause is kept in ex['_why'] (stage 0
    swallowed it: the tables showed their headers only, with no reason)"""
    ex={}
    if ES('panels_truth',True): ex['_why']={}
    try: ex['consensus']=consensus_view()
    except Exception as e_: ex['consensus']=None; _lwhy(ex,'consensus',e_)
    try:                                                   # 9.9.15: what failed, on the page (until now only in the log)
        ex['fails']=dict(bar=[dict(part=k_,times=SFN.get(k_,0),last=str(v_).strip().splitlines()[-1][:200]) for k_,v_ in list(SF.items())],
                         jobs=[dict(job=j_.get('label') or n_,fails=j_.get('fails'),last_fail=j_.get('last_fail'),cause=j_.get('cause'),error=j_.get('error'),last_ok=j_.get('last_ok'),waiting=bool(j_.get('waiting_since')),how=j_.get('last_how'))
                               for n_,j_ in list(JOBS.jobs.items()) if j_.get('error') or j_.get('waiting_since')],
                         learner_age_days=oos_age_days(),combined=dict(day=(S.get('combined') or {}).get('day'),refreshed=(S.get('combined') or {}).get('refreshed')))
    except Exception as e_: ex['fails']=None; _lwhy(ex,'fails',e_)
    for k_,fn_ in (('super',super_view),('replay',replay_view),('multi',multi_view),('arena',lambda: arena().view()),('diversity',diversity_view),('tradeplan',lambda: dict(now=tradeplan_now(),tally=TPX['t'].view() if TPX['t'] is not None else None)),('constants',lambda: KST.view(exec_mode(),b_._wait_h() if (b_:=ACCTS.get('main') or LVB) is not None else None)),('pace',lambda: dict(PACE,bar_cache=BARC.stats if BARC else None,merge_view=bool(MBUF.get('buf')),merge_fallbacks=MBUF.get('fallbacks',0))),
                   ('v7lab',lambda: json.load(open(f'{HOME}/state/v7lab.json',encoding='utf-8')) if os.path.exists(f'{HOME}/state/v7lab.json') else None),
                   ('one',one_view),('research',lambda: research().view()),('execlearn',exec_view)):      # 9.9.14
        try: ex[k_]=fn_()
        except Exception as e_: ex[k_]=None; _lwhy(ex,k_,e_)
    try: ex['liveness']=LVW.view()
    except Exception as e_: ex['liveness']=None; _lwhy(ex,'liveness',e_)
    try: ex['brain']=LRN.brain_errors(AIB.st.get('decisions'))
    except Exception as e_: ex['brain']=None; _lwhy(ex,'brain',e_)
    try:
        r7=CUR.get('r7'); D7_=r7['days'] if r7 else None
        ex['chain']=CCH.view(HOME,D7_,AIB.st.get('decisions'),PMG.load(HOME))
    except Exception as e_: ex['chain']=None; _lwhy(ex,'chain',e_)
    try: ex['scanner']=cached('scanner',lambda: SCAN.view(CUR.get('m'),f'{HOME}/data/record'),900)
    except Exception as e_: ex['scanner']=None; _lwhy(ex,'scanner',e_)
    try:                                                                        # 9.9.3: computed daily in loop_job (against the test's promise); here only when missing
        dec=R99.get('decay')
        if dec is None: dec={LP.FAM.get(k_,{}).get('label',k_):c_ for k_,c_ in LRN.decay_vs_promise(LOOP.series).items()}; R99['decay']=dec
        ex['decay']=dec
    except Exception as e_: ex['decay']=None; _lwhy(ex,'decay',e_)
    try:                                                                        # the gap between V7's paper book and holding, last 90 days: direction / cost / timing
        r7=CUR.get('r7'); d7=r7['days'] if r7 else None; s7=LOOP.series('v7'); sh=LOOP.series('hold'); pr=CUR.get('pr')
        if d7 is not None and len(s7)>10 and len(sh)>10 and pr is not None:
            cut=s7.index[-1]-pd.Timedelta(days=90); s7=s7[s7.index>=cut]; sh=sh[sh.index>=cut]
            t_=pd.to_numeric(d7['target'],errors='coerce'); t_=t_*100 if t_.abs().max()<=1.0001 else t_; t_.index=pd.DatetimeIndex(d7.index).tz_localize(None) if pd.DatetimeIndex(d7.index).tz is not None else pd.DatetimeIndex(d7.index)
            cl_=pr['d'].close.astype(float); cl_.index=cl_.index.tz_localize(None) if cl_.index.tz is not None else cl_.index
            fee_=None
            for fc in ('fees','fee','fees_usd'):
                if fc in d7: f_=pd.to_numeric(d7[fc],errors='coerce').fillna(0.); f_.index=t_.index; fee_=float(f_[f_.index>=cut].sum()/float(s7.iloc[0])) if fc=='fees_usd' else float(f_[f_.index>=cut].sum()); break
            sp_=LRN.split_gap(s7,sh,t_,pd.Series(100.,index=t_.index),cl_,fees_core=fee_ or 0.,fees_fam=0.)
            if sp_: sp_.update(core='V7 (נייר)',family='החזקה',fees_known=fee_ is not None)
            ex['split']=sp_
    except Exception as e_: ex['split']=None; _lwhy(ex,'split',e_)
    ex['f4']=R99.get('f4')
    return lrn().view(ex)
def book_depth(side):
    """BTC within 0.1% on the side an order takes, from the recorder's CEX.IO book (None when there is no recent book)."""
    try:
        bk=cex_book_now()
        return EXE.depth_from_book(bk,side) if bk else None
    except Exception: return None
REFVOL={'day':None,'v':None}
def ref_vol(I_):
    """V0.11 stage 2 (S2B, D13.2): the jump sentinel's inputs, once a UTC day from the engine's Bitstamp 5-minute bars: the 288 slot shares of the
    daily variance (trailing 365 days) and sigma_day, a log-HAR forecast of the day's 5-minute realized volatility (refprice.vol). None while
    enforce.sentinel is off or the history is short; never raises."""
    if EN('sentinel')=='off' or not I_: return None
    d_=time.strftime('%Y-%m-%d',time.gmtime())
    if REFVOL['day']!=d_:
        REFVOL['day']=d_
        try:
            import refprice as RFP
            b5_=I_['b5'].close.iloc[-(400*288):]
            REFVOL['v']=RFP.vol(list(zip((b5_.index.as_unit('s').asi8).tolist(),b5_.values.astype(float).tolist())))
        except Exception: log('ref vol',traceback.format_exc()[-300:]); REFVOL['v']=None
    return REFVOL['v']
def ref_extra(I_=None):
    """V0.06: what every plan carries for the order record (livebot._life): the Binance and Bitstamp mids from the recorder when fresh, and
    the dollar-shekel rate when the user keeps one (config.json tax.usd_ils, or data/collect/usd_ils.csv: t,rate). Never raises.
    V0.11 stage 2 (S2B): plan['ref_vol'], the jump sentinel's daily inputs (ref_vol), when enforce.sentinel is not off. A field of its own (fix
    round): plan['ref'] holds prices only, as in V0.06; the first build put a dict among them and the chase's inside-peg price was lost."""
    out={}
    try:
        R_=(getattr(REC[0],'book_now',None) or {}) if REC[0] else {}; ref_={}
        for v_ in ('binance','bitstamp'):
            b_=R_.get(v_)
            if b_ and time.time()-float(b_.get('t') or 0)<=120 and b_.get('bid') and b_.get('ask'): ref_[v_]=round((float(b_['bid'])+float(b_['ask']))/2,2)
        if ref_: out['ref']=ref_
        try:
            v_=ref_vol(I_)
            if v_: out['ref_vol']=v_
        except Exception: pass
    except Exception: pass
    try:
        r_=cfgv('tax','usd_ils',None)
        if r_ is None and os.path.exists(f'{HOME}/data/collect/usd_ils.csv'):
            r_=float(open(f'{HOME}/data/collect/usd_ils.csv',encoding='utf-8').read().strip().splitlines()[-1].split(',')[-1])
        if r_: out['usd_ils']=float(r_)
    except Exception: pass
    return out
def cex_book_now(max_age_s=120):
    """V0.06: the recorder's latest CEX.IO book metrics (book_now['cex']), when fresh. Until V0.05 this called Recorder.view(t), which takes
    no argument, and read a key it does not have: the depth split of large orders never ran."""
    if not REC[0]: return None
    bk=(getattr(REC[0],'book_now',None) or {}).get('cex')
    return bk if bk and time.time()-float(bk.get('t') or 0)<=max_age_s else None
def execution_view():
    fm=LVB.fee_model() if LVB else None; bk=None
    try: bk=cex_book_now()
    except Exception: bk=None
    try: fa=FA.summary()
    except Exception: fa=None
    jp_=f'{LVB.dir}/journal.csv' if LVB else None
    v_=EXE.view(fm,None,f'{HOME}/data/record',bk,fa,None,journal=jp_,alt_fees=(conf.get('live') or {}).get('alt_fees')); v_['f3']=R99.get('f3') or v_.get('guard')
    try: v_['liqmap']=liq_view()
    except Exception: v_['liqmap']=dict(ok=False,why='המפה לא נבנתה')
    try: v_['leadlag']=cached('leadlag',lambda: EXE.leadlag(f'{HOME}/data/record'),3600)       # 9.9.1: who leads, from the second recordings (heavy: once an hour)
    except Exception: v_['leadlag']=None
    # V0.11 stage 1 (P58 fix round, engine_safety.fee_display_min_move): the risk page's "fee and cost" table shows the decision threshold (the
    # minimum move) in place of the fee rate the account pays, as the live page's cards do; the cost of each fill stays (the ledger)
    v_['fee_hidden']=bool(ES('fee_display_min_move',True))
    if v_['fee_hidden'] and LVB is not None:
        try: m_=live_move(LVB); v_['move']={k_:m_.get(k_) for k_ in ('mode','mode_he','min_move_pct','decides','note')}; v_['move']['hv_floor_pct']=round(float(((m_.get('decisions') or {}).get('hv_target') or {}).get('use'))*100,4)
        except Exception: v_['move']=None
    return v_
def venue_has_keys(n_,b_):
    """9.9.4: the readiness page asked the account's venue for has_keys(); the real venue (livebot.RealVenue) has it on its API client
    (venue.api), so on a real install /api/ready failed with AttributeError and the page showed only that."""
    v_=getattr(b_,'venue',None)
    for o_ in (v_,getattr(v_,'api',None)):
        f_=getattr(o_,'has_keys',None)
        if callable(f_):
            try: return bool(f_())
            except Exception: return False
    return os.path.exists(f'{HOME}/secrets/cex_keys{"" if n_=="main" else "_"+n_}.json')
def ready_view():
    def build():
        t_={}
        try: t_=json.load(open(f'{HOME}/app/test_results.json',encoding='utf-8'))
        except Exception: pass
        m=CUR.get('m'); age=None if m is None or not len(m) else time.time()-m.index[-1].timestamp()-60
        rec=f'{HOME}/data/record'; rd=len(EXE.recorded_days(rec)) if os.path.isdir(rec) else 0
        keys={n_:venue_has_keys(n_,b_) for n_,b_ in ACCTS.items()}
        import glob as _gl; bk=sorted(_gl.glob(f'{HOME}/backups/*.zip')) if os.path.isdir(f'{HOME}/backups') else []
        ft=forward_texts()
        ctx=dict(version=PKG,tests=t_,history_days=None if CUR.get('pr') is None else int(len(CUR['pr']['d'])),last_minute_age_s=age,rec_days=rd,keys=keys,
                 modes={n_:b_.st.get('mode') for n_,b_ in ACCTS.items()},margin_stage=next((mb.st.get('stage') for mb in MARG.values()),None),
                 margin_discovered=any((mb.st.get('discovery') or {}).get('done') for mb in MARG.values()),harvest_mode=((LVB.st.get('harvest') or {}).get('mode') if LVB else None),
                 envelope_on=bool((LOOP.st.get('envelope') or {}).get('on')),ai_authority=bool(AIB.st['authority'].get('on')),experiment=any((b_.st.get('experiment') or {}).get('state')=='on' for b_ in ACCTS.values()),
                 backups=dict(count=len(bk),last=os.path.basename(bk[-1])[:40] if bk else None),f1=ft['F1'],f2=ft['F2'],f3=ft['F3'],f4=ft['F4'],
                 clock_offset_s=clock_offset(),port=S.get('port'))         # 9.9.3 (audit D6): the measured offset (9.9.2 never passed it, so the check always read 'not measured')
        if ES('keyscan_content',True): ctx['keys_by_content']=True       # V0.11 stage 1 (FB-8): a *key*.json outside secrets/ is judged by its content
        if ES('ready_live_truth',True):
            # V0.11 stage 1 (FB-10): "live price" is the live feed (the last trade this computer received), not the decision frame. Stage 0 used
            # the frame (CUR['m'], built at each 5-minute bar, so late by up to a bar plus the money step: 488 s on the owner's PC) and called it
            # the live price. The frame's age is still shown, beside it, and the collector's late sources with their cause.
            rx_=S.get('last_trade_rx'); ctx['live_age_s']=None if not rx_ else max(0.,time.time()-float(rx_)); ctx['frame_age_s']=age; ctx['ws']=S.get('ws')
            try: ctx['sources']=[r_ for r_ in ((C[0].snapshot() if C[0] else {}).get('sources') or []) if r_.get('state') in ('מיושן','כשל')]
            except Exception as e_: ctx['sources']=[dict(name='collector',state='כשל',why=type(e_).__name__)]
        if EN('drills')!='off': ctx['drill']=DRL.release_ok(HOME)             # V0.11 S2D (X3 (d))
        if EN('security')!='off': ctx['attested']={n_:SEC.attested(HOME,n_) for n_,h_ in keys.items() if h_}      # V0.11 S2D (X7 S1)
        return RDY.check(HOME,ctx)
    r_=cached('ready',build,60); L_=SLOX.lines()
    return dict(r_,digest=L_) if L_ or EN('slo')!='off' else r_          # V0.11 S2D fix round (X3): the lines of the daily summary, 14 days, delivered or not
def portfolio_job(cl,days7,m):
    """9.4: the portfolio manager (portfolio.py) in shadow, once a day: the seven answers, the sleeves and the risk checks; and the steps forward test (F2)."""
    try:
        d7=days7.dropna(subset=['value']) if 'value' in days7 else days7; tg_=pd.to_numeric(d7['target'],errors='coerce').ffill() if 'target' in d7 else None
        if tg_ is not None and len(tg_.dropna()) and tg_.abs().max()<=1.0001: tg_=tg_*100                 # V7's days hold the target as a fraction (0.25 = 25%)
        va_=pd.to_numeric(d7['value'],errors='coerce') if 'value' in d7 else None
        sb_=pd.to_numeric(d7['short_btc'],errors='coerce').fillna(0.) if 'short_btc' in d7 else None; px_=float(cl.iloc[-1])
        v7_=dict(target_pct=float(tg_.iloc[-1]) if tg_ is not None and len(tg_) else None,prev_target_pct=float(tg_.iloc[-2]) if tg_ is not None and len(tg_)>1 else None,
                 value=float(va_.iloc[-1]) if va_ is not None and len(va_) else None,peak=float(va_.cummax().iloc[-1]) if va_ is not None and len(va_) else None,
                 short_pct=float(sb_.iloc[-1]*px_/va_.iloc[-1]*100) if sb_ is not None and va_ is not None and len(sb_) and va_.iloc[-1] else None)
        lr_=np.log(cl.astype(float)).diff(); sd_=lr_.rolling(30).std(); s_now=float(sd_.iloc[-1]) if len(sd_) else None; hist_=sd_.iloc[-3*365:].dropna()
        vol_=dict(daily=s_now,pctile=float((hist_<=s_now).mean()*100) if s_now==s_now and len(hist_) else None)
        lv_=(LVB.status or {}) if LVB else {}; ky_=lv_.get('keys') or {}
        real_=dict(mode=lv_.get('mode'),equity=lv_.get('equity'),has_keys=bool(ky_.get('key') and ky_.get('secret')),not_trading=lv_.get('not_trading'))
        try: ev_=EVT.now()
        except Exception: ev_={}
        ctx=dict(day=str(cl.index[-1].date()),price=S.get('price'),v7=v7_,vol=vol_,real=real_,forecasts=(S.get('combined') or {}).get('rows'),shrink1d=S.get('shrink1d'),
                 registry=(lambda s_: s_.get('passed_now_ids',s_['passed_ids']))(REG.summary()),events=ev_,harvest=dict(mode=(lv_.get('harvest') or {}).get('mode')),margins=[dict(stage=m_.st.get('stage')) for m_ in MARG.values()],**rc99_ctx())
        dec=PMG.decide(ctx); PMG.record(HOME,dec); set_(portfolio=dict(day=dec['day'],action=dec['action'],warnings=dec['warnings']))
    except Exception: log('portfolio manager',traceback.format_exc()[-400:])
    try: set_(steps_f2=(STP.f2_update(m,HOME) or {}).get('per_tf'))
    except Exception: log('steps forward',traceback.format_exc()[-400:])
STC={}
def steps_view(force=False):
    """9.4: steps inside the trend on every time frame (steps.py), at most once every 5 minutes."""
    if not force and STC.get('v') is not None and time.time()-STC.get('t',0)<300: return STC['v']
    m=CUR.get('m')
    if m is None or not len(m): return dict(ok=False,why='הנתונים עוד נטענים')
    if STC.get('rs') is None: STC['rs']=STP.research(HOME)
    v_=STP.view(m,HOME,STC['rs']); v_['until']=str(m.index[-1])[:16]; STC.update(v=v_,t=time.time()); return v_
def errors_job(cl,I_):
    """9.3: the error engine (errors.py), once a day after the forecasts are graded: what was wrong, how much and why."""
    try:
        led={}
        try: led['v7']=pd.read_csv(LED7)
        except Exception: pass
        jr={}
        for n_,b_ in list(ACCTS.items()):
            p_=f'{b_.dir}/journal.csv'
            if os.path.exists(p_):
                try: jr[n_]=pd.read_csv(p_)
                except Exception: pass
        v_=ERR.build(HOME,pred=PLG._load(HOME),close=cl,bars=I_['b5'],ledgers=led,journals=jr,fill=FA.summary(),fmap=fmap_track(),tests=REG.all_(),rec_dir=f'{HOME}/data/record',
                     shrink=S.get('shrink1d'),fee=harvest_fee(),events=list(EVT.FED) if isinstance(EVT.FED,(list,tuple)) else str(EVT.FED).split(),fee_verified=fee_verified_now())
        set_(errors=dict(made=v_['made'],headline=v_['headline'][:6],ideas=len(v_.get('ideas') or [])))
    except Exception: log('error engine',traceback.format_exc()[-400:])
TFC={}
def tf_view(force=False):
    """9.3: the all-timeframes engine (tfengine.py), at most once a minute."""
    if not force and TFC.get('v') is not None and time.time()-TFC.get('t',0)<60: return TFC['v']
    m=CUR.get('m')
    if m is None or not len(m): return dict(ok=False,why='הנתונים עוד נטענים')
    v_=TFE.view(m,HOME,f'{HOME}/data/record',lead_now()); v_['ok']=True; v_['gaps']=S.get('gaps'); v_['until']=str(m.index[-1])[:16]; TFC.update(v=v_,t=time.time()); return v_
def lead_now():
    """9.3: the paper lead (momentum on the week candle) and its forward test F1 against the V7 paper account."""
    try:
        pr=CUR.get('pr') or {}; d=pr.get('d')
        if d is None or not len(d): return None
        d=d[(d.index+pd.Timedelta(days=1))<=pd.Timestamp.now(tz='UTC')]; st0=LOOP.st.get('mom_w_start')
        return TFE.lead_view(d,st0,LOOP.series('v7')) if st0 else dict(ok=False,why='מתחיל בריצה היומית הראשונה של 9.3')
    except Exception: log('lead',traceback.format_exc()[-300:]); return None
OFF=f'{HOME}/data/official'
def daily_reconcile(start):
    """Downloads a fresh copy of the official minute file, runs the frozen V7 command line on it alone and compares with what the bot did live."""
    try:
        os.makedirs(OFF,exist_ok=True); p_=f'{OFF}/btcusd_bitstamp_1min_latest.csv'
        # the official file is about 55MB, so it is fetched every two days (about 0.8GB a month), and the check runs only on a new copy
        if os.path.exists(p_) and time.time()-os.path.getmtime(p_)<44*3600:
            if S.get('reconcile') is None and os.path.exists(f'{HOME}/state/reconcile/last.json'): set_(reconcile=json.load(open(f'{HOME}/state/reconcile/last.json',encoding='utf-8')))
            if S.get('reconcile') is not None: return
        else:
            RAW=os.environ.get('BOT_OFFICIAL_URL','https://raw.githubusercontent.com/ff137/bitstamp-btcusd-minute-data/main/data/updates/btcusd_bitstamp_1min_latest.csv')
            with urllib.request.urlopen(urllib.request.Request(RAW,headers={'User-Agent':'btc-paper-bot'}),timeout=300) as r,open(p_+'.part','wb') as f: shutil.copyfileobj(r,f,1<<20)
            os.replace(p_+'.part',p_)
        fc=None
        if os.path.exists(PINF):
            os.makedirs(f'{HOME}/state/reconcile',exist_ok=True); fc=f'{HOME}/state/reconcile/funding.csv'; x_=pd.read_csv(PINF); pd.DataFrame({'date':x_.d,'rate':x_.v}).to_csv(fc,index=False)
        cmc=None; led_=LED7; oci_=OCK.get('info') or {}
        if ES('reconcile_same_onchain'):
            # 9.9.5: the on-chain rows and the live ledger are taken at one moment: after a pending source switch (reprep) has run and the
            # replay has rewritten the ledger from that prep. The ledger is copied now; 9.9.4 read it only after the frozen run (minutes), so a
            # switch or a Coin Metrics update meanwhile compared the frozen code on one data set with a ledger built on the other
            for _ in range(40):
                if not OCK.get('reprep') and (not os.path.exists(LED7) or os.path.getmtime(LED7)>=float(OCK.get('prep_t') or 0.)): break
                time.sleep(30)
            oci_=OCK.get('info') or {}; cmf_=OCK.get('cm_used'); os.makedirs(f'{HOME}/state/reconcile',exist_ok=True)
            if os.path.exists(LED7):
                try: led_=f'{HOME}/state/reconcile/ledger_live.csv'; shutil.copyfile(LED7,led_+'.tmp'); os.replace(led_+'.tmp',led_)
                except Exception: led_=LED7
        if oci_.get('source')=='frozen+cm_live' and ES('reconcile_same_onchain'):
            # 9.9.5: the frozen command line reads the same on-chain rows as prep (the frozen file, then cm_live after it), in the frozen file's
            # layout: the frame the last prep used itself (a fresh read of cm_live could hold a day the collector added since)
            try:
                cmc=f'{HOME}/state/reconcile/cm_used.csv'
                if cmf_ is not None: cu_=cmf_
                else: lv_=cm_live_frame(); c0_=cm_frozen(); cu_=cm_merge(c0_,lv_) if lv_ is not None else c0_
                x_=cu_.copy(); x_.index=x_.index.strftime('%Y-%m-%d'); x_.index.name='time'; x_.to_csv(cmc+'.tmp'); os.replace(cmc+'.tmp',cmc)
            except Exception: cmc=None; log('reconcile on-chain file',traceback.format_exc()[-300:])
        o=OPS.reconcile(HOME,start,led_,fc,latest=p_,cm_csv=cmc); o['onchain']='frozen+cm_live' if cmc else 'frozen'; set_(reconcile=o); log('reconcile',o.get('status'),o.get('compared_until'),o['onchain'])
        try: json.dump(o,open(f'{HOME}/state/reconcile/last.json','w',encoding='utf-8'),ensure_ascii=False)
        except Exception: pass
        if o.get('status')=='לא תואם': tg('⚠️ בדיקת התאמה: הפעולות החיות שונות ממה שהקוד הקפוא מחשב מהקובץ הרשמי. פרטים בדף הניטור.')
    except Exception as e: set_(reconcile=dict(status='שגיאה',detail=type(e).__name__,t=time.strftime('%Y-%m-%d %H:%M'))); log('reconcile',traceback.format_exc()[-300:])
PANEL_ERR={}                                # V0.11 stage 1 (FB-9): a daily panel's job that failed inside (it catches its own error): when, why, at which stage
BRAINF=f'{HOME}/state/brain_now.json'
def brain_save(o):
    """V0.11 stage 1 (FB-9): the daily brain's result kept on disk, so the market state and the volatility forecast are on the page after a restart"""
    try: wjson(BRAINF,jclean(dict(o,saved=time.strftime('%Y-%m-%d %H:%M'))))
    except Exception: pass
def brain_restore():
    """V0.11 stage 1 (FB-9, engine_safety.panels_truth): at the start, the last daily brain from disk (marked as loaded), until today's is computed"""
    if not ES('panels_truth',True) or S.get('brain'): return False
    b0_=rjson(BRAINF)
    if isinstance(b0_,dict) and b0_.get('now'):
        if b0_.pop('portfolio_pending',None):          # the run that saved it stopped while the portfolio was being computed: not "computed now"
            b0_['portfolio_why']=f"החישוב של תיק האסטרטגיות מ-{b0_.get('saved') or 'הריצה הקודמת'} לא הסתיים: הבוט נסגר או הופעל מחדש באמצעו. הוא ירוץ שוב בחישוב היומי, כמה דקות אחרי ההפעלה"
        b0_['loaded']=True; set_(brain=b0_); return True
    return False
def brain_job(m,pr,I_,F):
    """Once a day: market states, volatility forecast, triggers, the defined setups, and the portfolio of sleeves (V7 without interest, V8, swing).
    V0.11 stage 1 (FB-9, engine_safety.panels_truth): the market state, HAR and the triggers go to the page as soon as they are computed; the
    portfolio follows (it waits up to 20 minutes for three paper sleeves and runs V7 and V8 over the whole history: on the owner's PC this part
    failed or never finished, and stage 0 published nothing at all, so the market state and HAR panels stayed empty). A failure is kept with its
    cause for the page (PANEL_ERR), and the result is kept on disk for the next start."""
    pt_=bool(ES('panels_truth',True)); pub_=False
    try:
        dc=complete_days(pr,I_); cl=dc.close; fu=W7.load_funding(collected=FUNDX); core=V.confirm(I_['E0'],5)
        rs=((S.get('research') or {}).get('setups69')) or {}
        o=BR.live(I_['b5'],cl,fu,core,rs)
        if pt_:
            PANEL_ERR.pop('brain',None); o['portfolio_why']='תיק האסטרטגיות מחושב עכשיו: הוא מחכה לשלושת חשבונות הנייר (V7 בלי ריבית, V8, תנודות) ומריץ את V7 ו-V8 על כל ההיסטוריה, וזה לוקח כמה דקות'
            o['portfolio_pending']=True                    # kept on disk with it: a restart during the wait is told as such (brain_restore)
            set_(brain=dict(o)); brain_save(o); pub_=True
        for _ in range(40):                                        # the sleeves must exist first (the swing account appears a minute after start)
            if all(S.get(k) for k in ('v7n','v7v','s1')) and (S.get('swing') or {}).get('hist_exits') is not None: break
            time.sleep(30)
        n_=decide_v7(m,pr,'2016-01-01',I_,F,hist=True,no_rf=True)['days'].value; v_=decide_v7vt(m,pr,'2016-01-01',I_,F,hist=True)['days'].value
        days=n_.index[n_.index>=pd.Timestamp('2017-01-01',tz=n_.index.tz)]
        ex=pd.DataFrame((S.get('swing') or {}).get('hist_exits') or [],columns=['exit','net'])
        R_=pd.DataFrame({'v7n':n_.pct_change().reindex(days),'v7v':v_.pct_change().reindex(days),'s1':BR.daily_from_trades(ex.assign(exit=pd.to_datetime(ex.exit,utc=True)) if len(ex) else ex,days)}).fillna(0.)
        pfr,w=BR.portfolio(R_); R_['pf']=pfr; m22=R_.index>=pd.Timestamp('2022-01-01',tz=R_.index.tz); px_=cl.reindex(R_.index).ffill()
        res={k:{**BR.metrics(R_[k][m22]),'btc':round(float(BR.metrics(R_[k][m22])['final']/px_[m22].iloc[-1]),5)} for k in R_.columns}
        res['hold']={**BR.metrics(px_[m22].pct_change().fillna(0)),'btc':round(1000/float(px_[m22].iloc[0]),5)}
        dsr={k:{n:BR.deflated_sharpe(R_[k][m22],n)['dsr'] for n in (100,500,1000)} for k in R_.columns}
        wn={k:round(float(x),4) for k,x in w.iloc[-1].items()}
        s_=snapshot(); vals={k:s_[k]['value'] for k in ('v7n','v7v','s1') if isinstance(s_.get(k),dict) and s_[k].get('value') is not None}; mo=pd.Timestamp.now(tz='UTC').strftime('%Y-%m')
        pf_=json.load(open(PFF,encoding='utf-8')) if os.path.exists(PFF) else None
        if len(vals)==3:
            if pf_ is None:
                pf_=dict(start=pd.Timestamp.now(tz='UTC').strftime('%Y-%m-%d %H:%M'),baseline=dict(value=1000.,price=float(s_['price']),time=pd.Timestamp.now(tz='UTC').strftime('%Y-%m-%d %H:%M')),months={})
                pf_['months'][mo]=dict(weights=wn,start_values=vals,value=1000.)
            elif mo not in pf_['months']:
                v0=BR.pf_value(pf_,vals); pf_['months'][mo]=dict(weights=wn,start_values=vals,value=v0)   # new weights on the first day of each month
            json.dump(pf_,open(PFF+'.tmp','w',encoding='utf-8'),ensure_ascii=False); os.replace(PFF+'.tmp',PFF)
        o['portfolio']=dict(weights_next=wn,weights_now=(pf_ or {}).get('months',{}).get(mo,{}).get('weights'),since2022=res,dsr=dsr,start=(pf_ or {}).get('start'))
        if pt_:
            o.pop('portfolio_why',None); o.pop('portfolio_pending',None)
            if len(vals)<3: o['portfolio_why']='התיק החי נבנה מ-3 חשבונות נייר; חסרים עכשיו: '+', '.join(TL.PAPER_NAMES.get(k_,k_) for k_ in ('v7n','v7v','s1') if k_ not in vals)+'. הבדיקה מ-2022 למטה כבר חושבה'
        set_(brain=o); log('market brain',o['now'] and o['now']['name'])
        if pt_: brain_save(o)
    except Exception as e_:
        log('market brain',traceback.format_exc()[-500:])
        if pt_:
            PANEL_ERR['brain']=dict(t=time.strftime('%Y-%m-%d %H:%M'),cause=HLT.Heavy.cause(e_),error=f'{type(e_).__name__}: {str(e_)[:120]}',stage='portfolio' if pub_ else 'market')
            if pub_:
                with L: b_=dict(S.get('brain') or {})
                b_.pop('portfolio_pending',None); b_['portfolio_why']=f"חישוב תיק האסטרטגיות נכשל ב-{PANEL_ERR['brain']['t']}: {PANEL_ERR['brain']['cause']}. ינוסה שוב בחישוב היומי הבא (אחרי סגירת היום, 00:00 UTC)"; set_(brain=b_); brain_save(b_)
def _job_he(name,when_he):
    """V0.11 stage 1 (FB-9): where a panel's job stands, in words, from its own failure record (PANEL_ERR) and the job gate's (state/jobs.json)"""
    e_=PANEL_ERR.get(name); j_=(JOBS.jobs.get(name) or {})
    if e_: return f"החישוב נכשל ב-{e_['t']}: {e_['cause']} ({e_['error']}). ינוסה שוב: {when_he}"
    if j_.get('waiting_since'): return f"החישוב ממתין להרצה: {j_.get('last_how') or 'ממתין לזיכרון פנוי'}. {when_he}"
    if j_.get('error'): return f"החישוב נכשל ב-{j_.get('last_fail')}: {j_.get('cause') or j_.get('error')}. ינוסה שוב: {when_he}"
    if j_.get('skipped_busy') and not j_.get('last_ok'): return f"החישוב עוד לא רץ: התור של העבודות הכבדות היה תפוס ({j_.get('busy_with') or 'עבודה אחרת'}). {when_he}"
    if not j_.get('last_ok'): return f"החישוב עוד לא רץ מאז ההפעלה. {when_he}"
    return f"החישוב רץ לאחרונה ב-{j_['last_ok']} ולא החזיר את החלק הזה. {when_he}"
def panel_status():
    """V0.11 stage 1 (FB-9, engine_safety.panels_truth): for each panel the owner saw empty (market state, HAR, swing model, strategy portfolio):
    has it data, and if not, why and when it fills. Read by the monitor page (snapshot()['panels'])."""
    with L: b_=dict(S.get('brain') or {}); sw_=dict(S.get('swing') or {}); have_={k_:bool(S.get(k_)) for k_ in ('v7n','v7v','s1')}
    day_='מחושב פעם ביום: כמה דקות אחרי ההפעלה ואחרי כל סגירת יום (00:00 UTC)'; out={}
    out['market']=dict(ok=bool(b_.get('now')),why=None if b_.get('now') else 'מצב השוק: '+_job_he('brain',day_))
    har_=b_.get('har') or {}
    out['har']=dict(ok=bool(har_),why=None if har_ else ('תנודתיות צפויה: '+(_job_he('brain',day_) if not b_ else 'החישוב היומי רץ אבל לא החזיר תחזית (חסרים נתוני ימים מלאים)')))
    out['swing']=dict(ok=bool(sw_.get('rows')),why=None if sw_.get('rows') else 'מודל התנודות: '+_job_he('swing','מחושב כל 4 שעות, כשהתור של העבודות הכבדות פנוי'))
    pf_=b_.get('portfolio') or {}; miss_=[TL.PAPER_NAMES.get(k_,k_) for k_,v_ in have_.items() if not v_]
    pw_=b_.get('portfolio_why') or (('התיק החי נבנה מ-3 חשבונות נייר; חסרים עכשיו: '+', '.join(miss_)) if miss_ else None)
    out['pf']=dict(ok=bool(pf_.get('since2022')),why=None if pf_.get('since2022') and not pw_ else ('תיק האסטרטגיות: '+(pw_ or _job_he('brain',day_))))
    if b_.get('saved') and b_.get('loaded'):
        # the restored state stays on the page; where today's calculation stands is said beside it (a failure with its cause, a wait, not run yet)
        out['market']['note']=f"מצב השוק ותחזית התנודתיות מהחישוב השמור מ-{b_.get('saved')} (לפני ההפעלה). החישוב של היום: "+_job_he('brain',day_)
        out['har']['note']=out['market']['note']
        if PANEL_ERR.get('brain'): out['market']['stale']=out['har']['stale']=True
    return out
def eth_job():
    st_=f'{HOME}/state/eth.json'
    if os.path.exists(st_) and time.time()-os.path.getmtime(st_)<6*86400: return
    try:
        r=TL.run([sys.executable,'-X','utf8','-I',f'{HOME}/app/eth.py',HOME,os.environ.get('BOT_ETH_MAXREQ','1200')],capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=5400,env=HLT.child_env({**os.environ,'PYTHONUTF8':'1'}))
        if os.path.exists(st_): set_(eth=json.load(open(st_,encoding='utf-8')))
        log('eth replication',(r.stdout or r.stderr).strip()[-200:])
    except Exception: log('eth',traceback.format_exc()[-300:])
def scan_others():
    try:
        o_=HLT.other_bots(HOME); OTHERS.update(list=o_,t=time.time())
        if o_ and not OTHERS.get('warned'):
            OTHERS['warned']=True; tg('אזהרה: פועל במחשב עוד בוט: '+'; '.join(f"גרסה {x['version']} ({x['folder']}, פורט {x['port']})" for x in o_)+'. שני בוטים מתחלקים בזיכרון, ועם מפתחות בשניהם יסחרו באותו חשבון. סגור את הישן.')
        if not o_: OTHERS['warned']=False
    except Exception: pass
def halt_all(why='עצירה כללית מהדף',wait_s=90.):
    """9.9.2: one stop for every real-money executor (spot and margin). 9.9.3 (audit Z11): every account's early stop flag is set first
    (none waits for another's lock), then each account is halted in its own thread, so a second account no longer goes on sending
    orders while the first one's step holds its lock (9.9.1/9.9.2 halted them one after another: 4 s and more for the second)."""
    out_={}; items=[('spot',n_,b_) for n_,b_ in list(ACCTS.items())]+[('margin',n_,m_) for n_,m_ in list(MARG.items())]
    # V0.10: a waiting request to turn a harvest to real money ends with the stop (until V0.09 it applied 24 hours later under the halt); its
    # dollars set aside go back at the next minute, so no account's lock is waited for before the halts. Every waiting harvest request, also
    # one of an account that is no longer there (engine_safety.gov_stop_ends; off = V0.09: the requests stay)
    if ES('gov_stop_ends',True):
        try: ks_=[k_ for k_ in (_gov_load().get('pending') or {}) if str(k_).startswith('harvest_real:')]
        except Exception: ks_=[]
        # V0.11 (RISK-1 fix round; engine_safety.one_down_only): and a waiting request for the one decision's steps above V7 (it was applied 24 hours
        # later under the stop, and was on once the user resumed)
        for k_ in sorted(set(ks_)|{'harvest_real:'+n_ for n_ in list(ACCTS.keys())}|({'one_real'} if ES('one_down_only',True) else set())):
            try: gov_cancel(k_,why,sync=False)
            except Exception as e_: log('halt_all gov_cancel',k_,repr(e_)[:160])
        raises_end(why)          # V0.11 stage 2 (S2C): and the waiting starts of a sleeve and approvals of a route
    if not ES('halt_parallel'):
        for k_,n_,b_ in items:
            try: (b_.halt('manual',why) if k_=='spot' else b_.halt(why)); out_[n_]='עצר'
            except Exception as e_: out_[n_]=f'שגיאה: {type(e_).__name__}'
        return out_
    for k_,n_,b_ in items:
        try:
            if hasattr(b_,'flag_halt'): (b_.flag_halt('manual',why) if k_=='spot' else b_.flag_halt(why))
            else: b_._halt_now=('manual',why) if k_=='spot' else why
        except Exception: pass
    def one(k_,n_,b_):
        try: (b_.halt('manual',why) if k_=='spot' else b_.halt(why)); out_[n_]='עצר'
        except Exception as e_: out_[n_]=f'שגיאה: {type(e_).__name__}'
    th=[threading.Thread(target=one,args=x,name='halt_'+x[1],daemon=True) for x in items]
    for t_ in th: t_.start()
    end_=time.time()+wait_s
    for t_ in th: t_.join(max(0.,end_-time.time()))
    for k_,n_,b_ in items: out_.setdefault(n_,'סומן לעצירה; הביטולים עוד רצים')
    return out_
def orderly_exit(code,why):
    """9.9.3 (stage 2, engine batch C3): before the engine exits on purpose (upgrade, restore, migration, Ctrl+C), each spot account
    cancels its own orders (LiveBot.cancel_all_bot_orders; website orders stay), all accounts at once, at most ~30 s. Then the
    recorder is flushed and the process exits with its code. 9.9.3 batch C7: the orders that protect a position (Stop Limit, resting
    take-profit sells) stay on the exchange, and no account places a new order from the first cancel on (live.safety.exit_*)."""
    if ES('cancel_on_exit'):
        res={}
        def one(n_,b_):
            try: res[n_]=b_.cancel_all_bot_orders(f'יציאה מסודרת של המנוע ({why})')
            except Exception as e_: res[n_]=dict(ok=False,error=type(e_).__name__)
        th=[threading.Thread(target=one,args=(n_,b_),daemon=True) for n_,b_ in list(ACCTS.items()) if hasattr(b_,'cancel_all_bot_orders')]
        for t_ in th: t_.start()
        end_=time.time()+float(ES('exit_cancel_wait_s',30) or 30)
        for t_ in th: t_.join(max(0.,end_-time.time()))
        if res: log('orderly exit: cancels',why,{k_:(v_ or {}).get('ok') for k_,v_ in res.items()})
    try: flush_rec()
    except Exception: pass
    if code is not None: os._exit(code)
def px_feed_loop():
    """8.1: every 5 seconds each real-money executor gets the live Bitstamp price for its price check (7.x-8.0 compared CEX.IO with the
    price of the last 5-minute bar, so a 2% move inside five minutes paused the account exactly when the harvest ladder should buy)."""
    while True:
        px_feed_once(); time.sleep(5)
def px_feed_once():
    try:
        p_=S.get('price')
        if p_:
            # 9.9.2: stamped with the time the last trade arrived (9.9.1 stamped 'now', so a dead stream looked fresh to the executor)
            for b_ in list(ACCTS.values()): b_.px_live=(float(p_),float(S.get('last_trade_rx') or 0))
            if EN('collar')!='off' or EN('venue')!='off' or EN('sentinel')!='off':
                # V0.11 stage 2 (S2B, M4 / X4): the recorder's Binance and Bitstamp mids with the time the recorder had them (a dead stream looks stale)
                R_=(getattr(REC[0],'book_now',None) or {}) if REC[0] else {}; rl_={}
                for v_ in ('binance','bitstamp'):
                    b_=R_.get(v_)
                    if b_ and b_.get('bid') and b_.get('ask'): rl_[v_]=(round((float(b_['bid'])+float(b_['ask']))/2,2),float(b_.get('t') or 0))
                for b_ in list(ACCTS.values()): b_.ref_live=rl_
            if ES('margin_px_live'):          # 9.9.3: the margin accounts get the same live price and stamp (they used the 5-minute bar)
                for mb_ in list(MARG.values()): mb_.px_live=(float(p_),float(S.get('last_trade_rx') or 0))
    except Exception: pass
LVW=LIV.Watch(HOME,notify=lambda t: tg(t),log=lambda *a: log(*a))      # 9.9.9: is every learning job alive (liveness.py)
def liveness_off():
    off=[]
    if not cfgv('scen','enabled',True) or not cfgv('scen','paper',True): off.append('scen')
    if not conf.get('lab_on',True): off.append('lab')
    if ES('replay_follows_freeze',True):
        # V0.11 (S0-19): a part frozen on purpose (freeze.*) is not "stale": its stamp stops by design. The replay writes state/replay.json from
        # the arena's hourly save, so with the arena frozen it is written only at the coins' daily gate (or not at all): not watched either
        if FRZ('arena'): off+=['arena','replay']
        if FRZ('multi'): off.append('multi')
        if FRZ('scen_bar') and 'scen' not in off: off.append('scen')
    return off
PHT={'ph':None,'t':time.time()}
BKS_={'next':0.}
def backup_tick(now=None):
    """V0.11 stage 1, batch F4 (FB-17, backup.sure): one look at the automatic backup: today's is made when there is none (auto_backup_v2:
    written to the disk, opened and checked, its result kept for the pages), after the money step and at a low priority; after a failure
    the next try is retry_min minutes later (fix round: x2, x4, x8 after more failures in a row), and every third failure in a row is a critical
    alert (the outbox)"""
    now=time.time() if now is None else now
    if now<BKS_['next']: return None
    try: HLT.money_wait(120.)
    except Exception: pass
    low_=False
    try: low_=HLT._low_priority(True)
    except Exception: pass
    try: r_=TL.auto_backup_v2(HOME,PKG,log=lambda *a: log(*a))
    finally:
        if low_:
            try: HLT._low_priority(False)
            except Exception: pass
    if r_ and not r_.get('ok'):
        try: st_=TL.backup_status(HOME); f_=int(st_.get('fails') or 0)
        except Exception: st_={}; f_=1
        # F4 fix round (FB-17): fails is the failures in a row (0 after a good backup), and the next try backs off (retry_min, x2, x4, x8)
        BKS_['next']=time.time()+float(st_.get('retry_s') or TL.retry_s(f_))
        try:
            if f_>0 and f_%3==0: alert('engine',f"⚠️ הגיבוי האוטומטי נכשל {f_} פעמים ברצף ({r_.get('error')}). אין גיבוי של היום; הניסיון הבא בעוד {float(st_.get('retry_s') or TL.retry_s(f_))/60:.0f} דקות.")
        except Exception: pass
    return r_
def backup_loop():
    """V0.11 F4 (FB-17): the first automatic backup first_after_s (120 s) after the start when today has none, then a look every minute
    (one a day). Stage 0 waited 10 minutes for the hourly heavy-job slot, where on the owner's 4 GB computer it never ran."""
    time.sleep(max(0.,float(TL.BACKUP_CFG.get('first_after_s',120) or 0)))
    while True:
        try: backup_tick()
        except Exception: log('backup',traceback.format_exc()[-300:])
        time.sleep(60)
def auto_backup_job():
    try:
        r_=TL.auto_backup(HOME,PKG)
        if r_: log('auto backup',r_)
    except Exception as e: log('auto backup failed',type(e).__name__)
HBP={'t':0,'last':None}
def ops_ping():
    """V0.06 (ops.heartbeat_url): a dead-man ping every 5 minutes to an outside watcher (healthchecks.io or the like), sent only while the
    decision is fresh (under 15 minutes old). When the bot, the computer or the internet stops, the pings stop and the watcher alerts."""
    u_=str(cfgv('ops','heartbeat_url','') or '').strip()
    if not u_ or not u_.startswith('https://') or time.time()-HBP['t']<300: return
    dtm=S.get('decision_time')
    if not dtm: return
    age_=(dt.datetime.now(dt.timezone.utc)-dt.datetime.fromisoformat(dtm).replace(tzinfo=dt.timezone.utc)).total_seconds()
    if age_>900: return
    if EN('slo')!='off' and not SLOM.heartbeat_ok(age_,step_ages(),step_limit=float(POL.param('slo.step_ok_s',conf))): return      # V0.11 S2D (X3 (a)): and the executor of every real-money account finished a good step lately
    HBP['t']=time.time()
    def go():
        try: urllib.request.urlopen(urllib.request.Request(u_,headers={'User-Agent':'btc-bot-live'}),timeout=10).read(64); HBP['last']=dict(t=time.strftime('%Y-%m-%d %H:%M:%S',time.gmtime()),ok=True)
        except Exception as e_: HBP['last']=dict(t=time.strftime('%Y-%m-%d %H:%M:%S',time.gmtime()),ok=False,error=type(e_).__name__)
    threading.Thread(target=go,daemon=True).start()
SLO={'day':None}
def slo_daily(force_day=None):
    """V0.06: one line a day in state/slo.jsonl for the day before (UTC): the money path's p50/p95 seconds, the bars that had no decision,
    the restarts (stall exits), the memory peak and the paper stages' time. Read from the decision record (state/decisions)."""
    d_=force_day or (dt.datetime.now(dt.timezone.utc)-dt.timedelta(days=1)).strftime('%Y-%m-%d')
    if SLO['day']==d_ and not force_day: return None
    if not force_day and dt.datetime.now(dt.timezone.utc).hour<1: return None
    SLO['day']=d_; p_=f'{HOME}/state/slo.jsonl'
    try:
        if not force_day and os.path.exists(p_) and any(json.loads(x_).get('day')==d_ for x_ in open(p_,encoding='utf-8').read().splitlines()[-5:] if x_.strip()): return None
    except Exception: pass
    rows=[]
    try:
        for x_ in open(f'{HOME}/state/decisions/{d_[:7]}.jsonl',encoding='utf-8'):
            try:
                r_=json.loads(x_)
                if str(r_.get('bar') or '')[:10]==d_: rows.append(r_)
            except Exception: pass
    except Exception: pass
    ms_=sorted(float(r_['money_s']) for r_ in rows if r_.get('money_s') is not None)
    q_=lambda a,p: None if not a else round(a[min(len(a)-1,int(p*(len(a)-1)+.5))],2)
    bars={int(r_.get('cycle_id','')[9:11] or 0)*12+int(r_.get('cycle_id','')[11:13] or 0)//5 for r_ in rows if r_.get('money_ok')}
    st_=[]
    try: st_=[json.loads(x_) for x_ in open(f'{HOME}/state/stall.jsonl',encoding='utf-8') if x_.strip()]
    except Exception: pass
    mem_=None
    try:
        import resource as RS_; mem_=round(RS_.getrusage(RS_.RUSAGE_SELF).ru_maxrss/1024.)
    except Exception: pass
    paper_=sorted(sum(float((r_.get('stages') or {}).get(k_) or 0) for k_ in ('D','V3','V4','V5','V6')) for r_ in rows)
    rec=dict(day=d_,bars=len(rows),money_p50_s=q_(ms_,.5),money_p95_s=q_(ms_,.95),no_decision=max(0,288-len(bars)) if rows else None,
             money_fail=sum(1 for r_ in rows if r_.get('money_ok') is False),restarts=sum(1 for x_ in st_ if str(x_.get('t') or '')[:10]==d_),
             mem_peak_mb=mem_,paper_p95_s=q_(paper_,.95),paper_daily=bool(ES('paper_daily')))
    if ES('slo_v2',True):
        # V0.11 F3 (FB-12): each stage's p50/p95 (the slowest first), the money step's CPU and its waiting (wall minus CPU: the GIL, the page
        # file), the bars that began with research running, and the share of bars whose plan each trading account applied within 60 s of the
        # bar's close (S0-16 'applied'; the roadmap's gate for the incremental twin is 99.5%)
        sk_={}
        for r_ in rows:
            for k_,v_ in (r_.get('stages') or {}).items():
                try: sk_.setdefault(k_,[]).append(float(v_))
                except Exception: pass
        rec['stages_p95']=dict(sorted(((k_,q_(sorted(v_),.95)) for k_,v_ in sk_.items()),key=lambda z_: -(z_[1] or 0))[:8])
        rec['stages_p50']={k_:q_(sorted(sk_[k_]),.5) for k_ in rec['stages_p95']}
        cp_=sorted(float(r_['money_cpu_s']) for r_ in rows if r_.get('money_cpu_s') is not None); wt_=sorted(max(0.,float(r_['money_s'])-float(r_['money_cpu_s'])) for r_ in rows if r_.get('money_cpu_s') is not None and r_.get('money_s') is not None)
        rec.update(money_cpu_p95_s=q_(cp_,.95),money_wait_p95_s=q_(wt_,.95),research_at_money=sum(1 for r_ in rows if (r_.get('contention') or {}).get('research')),
                   money_over_30s=sum(1 for x_ in ms_ if x_>30))
        fm_=[float(r_['free_mb']) for r_ in rows if r_.get('free_mb') is not None]       # FB-14: the least free memory at a bar's start, and (Windows has no
        rec['free_min_mb']=round(min(fm_)) if fm_ else None                              # resource module) the process's peak working set
        if rec.get('mem_peak_mb') is None:
            try: rec['mem_peak_mb']=HLT.memory().get('proc_peak_mb')
            except Exception: pass
        with LOT: rec['live_minutes']=len(live)                                          # the live minutes held in memory and rewritten by persist() each bar
        try:
            ap_=applied_day(d_); rec['plan_applied']=ap_
            m_=ap_.get('main') or (next(iter(ap_.values())) if ap_ else None); rec['plan_applied_60s_pct']=(m_ or {}).get('pct60')
        except Exception: pass
    try:
        with open(p_,'a',encoding='utf-8') as f_: f_.write(json.dumps(rec,ensure_ascii=False)+'\n')
    except Exception: pass
    if not force_day and rows and ((rec['money_p95_s'] or 0)>60 or (rec['no_decision'] or 0)>12 or rec['restarts']): tg(f"📉 שורת השירות של {d_}: נתיב הכסף p95 {rec['money_p95_s']} שנ', נרות בלי החלטה {rec['no_decision']}, הפעלות מחדש {rec['restarts']}")
    return rec
def slo_view():
    try: L_=[json.loads(x_) for x_ in open(f'{HOME}/state/slo.jsonl',encoding='utf-8').read().splitlines()[-30:] if x_.strip()]
    except Exception: L_=[]
    return dict(ok=True,rows=L_,heartbeat=dict(url_set=bool(str(cfgv('ops','heartbeat_url','') or '').strip()),last=HBP['last']),**b5_view())
# ---------------------------------------------------------------- V0.11 stage 2, batch S2D (B5): X1, X3, X5, X7 in the engine
DQX=DQM.Monitor(HOME,log=lambda *a: log(*a)); DQL={'h':None,'day':None,'err':None}; B5={'dig':None,'sec':0.,'ret':None,'s9':None,'s9_day':None,'busy':None}
def b5_apply():
    """the switches of S2D into the modules that act on them (at the start, and once a minute)"""
    f_=EN('collect')!='off'; CLM.SAFE.update(forward=f_,alt1m=EN('dq')!='off' or EN('decision_feed')!='off')
    RCD.AGG.update(first=f_,floor_gb=float(POL.param('collect.disk_floor_gb',conf)) if f_ else 0.)
    a_=EN('asof')!='off'; ADT.ASOF['on']=a_; CRW.ASOF['on']=a_
    NEWS.clean=(lambda t_: PRVM.forward(t_)) if EN('privacy')!='off' else None
def live_accts(): return {n_:b_ for n_,b_ in list(ACCTS.items()) if b_.st.get('mode')=='live'}
def owner_stop(b_): return any(h_.get('kind')=='manual' for h_ in (b_.st.get('halts') or []))
# ---------- X1: the data-quality monitor
def dq_params(): return {k_:POL.param('dq.'+k_,conf) for k_ in ('xv_k','xv_floor','rep_n','stale_min','stale_move','day_min_frac','cm_jump','cm_stale_cols','cm_age_days')}
def dq_look(m,bar,force=False):
    """X1 (enforce.dq): the look at the data, before the day's preparation reads it and then once an hour: the last whole day and today against
    Binance's minutes, and the newest on-chain row. What it finds goes to data/quarantine and to the plan's part (dq_attach); the stored history is
    never touched. Never raises: a look that failed is told as one, it is not a pass"""
    if EN('dq')=='off': return None
    h_=int(bar//3600); d_=time.strftime('%Y-%m-%d',time.gmtime(bar-1))
    if not force and DQL['h']==h_ and DQL['day']==d_: return None
    DQL.update(h=h_,day=d_)
    try:
        alt_=C[0].alt_minutes() if C[0] is not None else None
        cm_=None
        try: cm_=cm_live_frame()
        except Exception: pass
        r_=DQM.look(m,int(bar)+60,alt=alt_,cm=cm_,p=dq_params()); new_=DQX.step(r_,d_); DQL['err']=None
        mo_=time.strftime('%Y-%m',time.gmtime(bar-1))
        if DQX.st.get('refit')!=mo_:                  # the models are fitted again on the whole history: what was quarantined in it since the month before is told (never removed)
            q_=DQM.quarantined(HOME,int(bar)-62*86400,int(bar)); DQX.refit(mo_,q_)
            if q_ and EN('slo')!='off': SLOX.note('dq','refit:'+mo_,f'נתונים: בהיסטוריה שהמודלים נבנים עליה החודש יש {len(q_)} קטעים שסומנו (data/quarantine)')
        for b_ in new_: log('data quality monitor',b_['k'],b_['what']); (SLOX.note('dq','dq:'+b_['key'],f"נתונים: {b_['he']} ({b_['what']})") if EN('slo')!='off' else None)
        return r_
    except Exception: DQL['err']=traceback.format_exc().strip().splitlines()[-1][:160]; log('data quality monitor',traceback.format_exc()[-300:]); return None
def dq_attach(dq_):
    """X1: the monitor's part of the plan's data-quality record, and in 'on' the cause that holds new entries only (the executor's entry-only
    list; sales, exits and the state machine do not read it)"""
    md_=EN('dq')
    if md_=='off' or not isinstance(dq_,dict): return dq_
    try:
        p_,b_=DQX.part(md_)
        if DQL['err']: p_.update(ok=None,error=DQL['err'])
        o_=dict(dq_,monitor=p_)
        if b_: o_.update(blocked=list(o_.get('blocked') or [])+[b_],ok=False)
        return o_
    except Exception: log('data quality part',traceback.format_exc()[-300:]); return dq_
# ---------- D10.5, D11.2: the day after each daily decision
RPH=f'{HOME}/state/replay_hash.jsonl'; DFD=f'{HOME}/state/decision_feed.jsonl'
def replay_row(px,raw,cm,day,n=6):
    """the inputs and the raw answer of V7ns on one whole day, from the frames given"""
    d_=pd.Timestamp(day,tz='UTC'); i_=px.index.get_loc(d_); w_=px.index[max(0,i_-n+1):i_+1]; c_=cm[cm.index<d_] if cm is not None else None
    row_={} if c_ is None or not len(c_) else {k_:c_[k_].iloc[-1] for k_ in ('CapMVRVCur','AdrActCnt','HashRate') if k_ in c_.columns}
    return DQM.decision_row(day,[float(px[t_]) for t_ in w_],[None if t_ not in raw.index or not np.isfinite(raw[t_]) else float(raw[t_]) for t_ in w_],row_,PKG,CFG_SHA)
def b5_daily(px,volx,E0,cm,idx,bsm,bnm):
    """once a day, after the decision (a record; the decision never waits for it): yesterday's decision made again from today's longer history
    and compared by its canonical hash (D10.5), and V7ns' target on the blended closes beside the live one (D11.2)"""
    day_=str(idx[-2].date()); out_={}
    if EN('dq')!='off':
        L_=_jl_tail(RPH,5); old_=next((r_ for r_ in reversed(L_) if r_.get('day')<day_),None)
        if old_ is not None:
            try: same_,dif_=DQM.replay_check(old_,replay_row(px,E0,cm,old_['day']))
            except KeyError: same_,dif_=None,['day']
            out_['replay']=dict(day=old_['day'],same=same_,diff=dif_)
            with open(f'{HOME}/state/replay_check.jsonl','a',encoding='utf-8') as f_: f_.write(json.dumps(dict(t=round(time.time()),day=old_['day'],same=same_,diff=dif_,code_then=old_.get('code'),code=PKG),ensure_ascii=False)+'\n')
            if same_ is False:
                log('replay hash',old_['day'],'differs',dif_)
                if EN('slo')!='off': SLOX.note('dq','replay',f"ההחלטה של {old_['day']} חושבה שוב ויצאה אחרת ({', '.join(dif_)}): מקור תיקן נתונים, או שהקוד לא קובע")
        if not any(r_.get('day')==day_ for r_ in L_): DQM.replay_note(HOME,replay_row(px,E0,cm,day_))
    if EN('decision_feed')!='off':
        R_={r_['day']:r_ for r_ in _jl_tail(DFD,500)}; new_={}
        for d_ in idx[-5:-1]:
            k_=str(d_.date())
            if k_ in R_: continue
            v_,used_=DQM.blend_close(int(d_.timestamp())+86400,bsm,bnm)
            if used_: new_[k_]=v_
        cl_={k_:r_.get('blend') for k_,r_ in R_.items() if r_.get('blend')}; cl_.update(new_); q_=px.iloc[:-1]; vx_=volx.iloc[:-1]; ix_=idx[:-1]
        s_=DQM.shadow_target(q_,cl_,lambda p_: core_E(p_,vx_,cm,ix_)[4],lambda e_: V.confirm(e_,5)); out_['feed']=dict(s_,day=day_)
        with open(DFD,'a',encoding='utf-8') as f_:
            for k_ in sorted(set(new_)-{day_}): f_.write(json.dumps(dict(day=k_,blend=new_[k_]))+'\n')
            if day_ not in R_: f_.write(json.dumps(dict(day=day_,t=round(time.time()),close=float(q_.iloc[-1]),blend=new_.get(day_),live=s_['live'],shadow=s_['shadow'],differs=s_['differs'],blended_days=s_['days']))+'\n')
        if s_['differs'] and EN('slo')!='off': SLOX.note('dq','feed',f"מקור מחיר משולב היה נותן יעד {100*s_['shadow']:.0f}% במקום {100*s_['live']:.0f}% (רישום בלבד)")
    B5['day']=out_; return out_
def b5_new_day(pr,m):
    """hands the day's frames to b5_daily in a thread of its own (copies: the bar goes on with the frames themselves)"""
    if EN('dq')=='off' and EN('decision_feed')=='off': return None
    d_=pr['d']; cm_=OCK.get('cm_used'); cm_=cm_ if cm_ is not None else cm_frozen(); px_,vx_=px_of(d_,cm_,d_.index); w_=m.iloc[-6*1440:]
    bsm_=((w_.index-pd.Timestamp(0,tz='UTC'))//pd.Timedelta(seconds=1)).to_numpy(np.int64).copy(),w_.close.to_numpy(float).copy(); bnm_=C[0].alt_minutes() if C[0] is not None else None
    return JOBS.thread('b5_daily',b5_daily,px_.copy(),vx_.copy(),pr['E0'].copy(),cm_.copy(),d_.index,bsm_,bnm_,wait=3600,tries=2,exclusive=False)
def feed_view():
    L_=[r_ for r_ in _jl_tail(DFD,500) if 'differs' in r_]; R_=_jl_tail(f'{HOME}/state/replay_check.jsonl',400)
    return dict(mode=EN('decision_feed'),days=len(L_),differs=sum(1 for r_ in L_ if r_['differs']),last=L_[-7:][::-1],replay=dict(n=len(R_),bad=[r_ for r_ in R_ if r_.get('same') is False][-7:]))
# ---------- X3: the heartbeat, the bars, the digest, the drill, the freeze
def step_ages():
    """seconds since the executor of each real-money account last finished a good step (its step_ok stamp); None: it has none"""
    out_=[]
    for b_ in live_accts().values():
        try: out_.append(time.time()-os.path.getmtime(f'{b_.dir}/step_ok'))
        except OSError: out_.append(None)
    return out_
def slo_bar(p_):
    """the bar that just closed into the promises: every real-money account applied its plan within a minute. Without real money (or while the owner's
    stop holds) it is counted and never told"""
    if EN('slo')=='off' or not p_ or not p_.get('accts'): return
    L_=live_accts(); run_={n_ for n_,b_ in L_.items() if not owner_stop(b_)}; w_=[v_ for n_,v_ in p_['accts'].items() if n_ in (run_ or p_['accts'])]
    SLOX.bar(p_['end'],all(v_ is not None and v_<=60 for v_ in w_),live=bool(run_))
def digest_extra():
    """what the day before left in the records, for the day's summary: what the shadow checks would have denied"""
    out_=[]
    try:
        for n_,b_ in list(ACCTS.items()):
            w_=sum(((b_.gate_view() or {}).get('would') or {}).values())
            if w_ and b_.st.get('mode') in ('live','shadow') and B5.get('would',{}).get(n_)!=w_: B5.setdefault('would',{})[n_]=w_; out_.append(('gate','would:'+n_,f'{n_}: שער הפקודות (צל) היה דוחה {w_} פקודות עד היום'))
    except Exception: pass
    return out_
def slo_digest():
    """the one message a day (from 06:00 UTC), and only when there is something to say"""
    if EN('slo')=='off' or time.gmtime().tm_hour<6: return None
    d_=time.strftime('%Y-%m-%d',time.gmtime())
    if B5['dig']==d_: return None
    B5['dig']=d_; x_=digest_extra(); ok_=bool(SLOX.waiting(d_))
    return SLOX.flush(x_ if ok_ else ())          # the shadow counts alone are no reason for a message
def freeze_why():
    try: return SLOX.freeze() if EN('slo')!='off' and EN('slo_freeze')!='off' else []
    except Exception: return []
def drill_job():
    """X3 (d): the monthly restore drill, in a process of its own on a copy, and the weekly copy to another disk when the owner chose a folder"""
    r_=DRL.run(HOME,PKG); log('restore drill','ok' if r_.get('ok') else r_.get('why'))
    if r_.get('ok') or not (r_.get('files') or DRL.newest(HOME)): return r_
    F_=DRL.streak(HOME); n_=len(F_)          # fix round: the first failure is told, and the third in a row (from then on one try a week); the rest are lines of the day's summary
    if n_==DRL.FAILS: alert('drill',f"⚠️ תרגיל השחזור לא עבר {n_} פעמים ברצף: {r_.get('why')}. הניסיון הבא בעוד שבוע; הגרסה הבאה חסומה עד שתרגיל יעבור. צור גיבוי חדש בדף הכלים ובדוק שיש מקום בדיסק.")
    elif r_.get('ok') is False and sum(1 for x_ in F_ if x_.get('ok') is False)==1: alert('drill',f"⚠️ תרגיל השחזור נכשל: {r_.get('why')}. הגיבוי של היום אולי לא ישוחזר; הגרסה הבאה חסומה עד שתרגיל יעבור.")
    elif EN('slo')!='off': SLOX.note('drill','restore',f"תרגיל השחזור לא עבר ({n_} ברצף): {r_.get('why')}")
    return r_
def offsite_job(o_):
    r_=DRL.offsite(HOME,o_,clean=PRV)          # the scrubber itself, also with enforce.privacy off: what leaves this computer by itself is always cleaned
    if r_ and not r_.get('ok') and EN('slo')!='off': SLOX.note('drill','offsite','העותק השבועי לדיסק אחר לא נוצר: '+str(r_.get('why')))
    return r_
def drill_tick():
    if EN('drills')=='off' or time.time()-STARTED<1800: return
    if DRL.newest(HOME) and DRL.due(HOME,every_days=float(POL.param('drills.every_days',conf))) and not (B5.get('drill') and B5['drill'].is_alive()): B5['drill']=JOBS.thread('restore_drill',drill_job,wait=3600,tries=0)
    o_=str(cfgv('backup','offsite_dir','') or '').strip()
    if o_ and DRL.offsite_due(HOME) and not (B5.get('off') and B5['off'].is_alive()): B5['off']=JOBS.thread('offsite_copy',offsite_job,o_,wait=3600,tries=0)      # a thread of its own: every file goes through the filter
# ---------- X5: what is late and what is about to be lost
def forward_tick():
    if EN('collect')=='off' or C[0] is None or B5['ret']==time.strftime('%Y-%m-%d %H',time.gmtime()): return
    B5['ret']=time.strftime('%Y-%m-%d %H',time.gmtime()); st_=C[0].fwd.st; t0_=min([float(x_['first']) for x_ in st_.values() if x_.get('first')] or [STARTED])
    A_=C[0].fwd.alarms(started=t0_,half=float(POL.param('collect.alarm_frac',conf)),last=float(POL.param('collect.alarm_last_frac',conf)))
    if EN('slo')!='off':
        for lv_,n_,t_ in A_: SLOX.note('data',f'{lv_}:{n_}',t_)          # every one of them is a line of the day's summary
    # fix round (the owner session's decision): one phone message for all the late streams together, when three quarters of a vendor's window have
    # passed on one of them; it counts in the budget. Again after a week, or a day later when another stream got there
    D_=sorted(n_ for lv_,n_,_ in A_ if lv_=='deadline'); W_=SLOX.st['weekly'].get('data') or {}; age_=time.time()-float(W_.get('t') or 0)
    if D_ and (not 0<=age_<7*86400 or (set(D_)-set(W_.get('names') or ()) and age_>=86400)):
        SLOX.st['weekly']['data']=dict(t=int(time.time()),names=D_); L_=[t_ for lv_,_,t_ in A_ if lv_=='deadline']+[t_ for lv_,_,t_ in A_ if lv_=='late']
        alert('data','⏳ נתונים שלא נאספים, ולחלקם עבר רוב הזמן שהספק שומר אותם: '+'; '.join(L_[:10]))
    elif W_ and set(W_.get('names') or ())-set(D_): W_['names']=[n_ for n_ in W_['names'] if n_ in D_]
# ---------- X7: the security checks
SECT=SEC.Trip(HOME)
def sec_would(b_,code,text,what):
    """what enforce.security_act would do: a line in the account's gate ledger, nothing else"""
    if EN('security_act')=='off': return
    with b_.lock: b_._block(code,text,sleeve='*',side='*',key=(code,what),extra=dict(would=what))
def sec_note(key_,t_):
    """a line about the security checks: in the day's summary, and with enforce.slo off in stage 1's daily report (report_loop)"""
    SLOX.note('security',key_,t_)
def security_accounts():
    """S1 and S3 for every real-money spot account (reading only); a margin account in its live stage is not covered, and the table says so"""
    L_=live_accts(); now=time.time(); P_=lambda k_: float(POL.param('security.'+k_,conf))
    for a_,ok_,why_,w_ in SEC.s1(HOME,list(L_),now,P_('attest_days'),P_('grace_days')):
        if ok_: continue
        sec_note('s1:'+a_,f'אבטחה: חשבון {a_}: {why_}. אשר בדף הבקרה שהמפתח מוגבל לקריאה ומסחר')
        if w_=='reducing': sec_would(L_[a_],'would_sec_reducing',f'אבטחה (צל): בלי אישור הרשאות המפתח החשבון היה עובר להקטנה בלבד ({why_})','reducing')
    for n_,b_ in L_.items():
        try: k_=b_.keys(); seen_,ords_=SEC.read_all(b_.api_factory(k_['key'],k_['secret']),b_.account(),now,SECT.since(n_,now))
        except Exception as e_: B5['s3_err']=dict(t=now,acct=n_,error=type(e_).__name__); continue
        for r_ in SECT.look(n_,seen_,ords_,now,fee_ccy=cfgv('ops','fee_currencies',[]) or []):
            t_=SEC.trip_text(n_,r_); log('security tripwire',n_,r_['level'],r_['asset'],r_['what'])
            if r_['level']=='digest':                 # the owner said "this was me" for it (or it is the list taken at the first look)
                if r_.get('say') or not r_['asset']: sec_note('s3:'+n_+r_['asset'],t_)
                continue
            if r_.get('tell'): alert('foreign' if r_['asset'] else 'engine',t_)          # fix round: every new movement, at most one message an hour for each asset, until the answer is "me"
            if r_['level']=='halt' and not r_.get('late'): sec_would(b_,'would_sec_halt','אבטחה (צל): היה עוצר את החשבון: '+r_['what'],'halt:'+r_['asset'])
        B5['s3']=dict(t=now,acct=n_,subs=len(seen_))
def security_tick():
    if EN('security')=='off' or time.time()-B5['sec']<600 or time.time()-STARTED<120: return
    B5['sec']=time.time(); security_accounts()
    d_=time.strftime('%Y-%m-%d',time.gmtime())
    if B5['s9_day']!=d_ and time.time()-STARTED>3600:
        B5['s9_day']=d_; n_,bad_=SEC.s9(sorted(SEC.lock_rows(f'{HOME}/requirements.txt'))); B5['s9']=dict(day=d_,n=n_,bad=bad_)
        if bad_: log('security packages changed',len(bad_),bad_[:3]); sec_note('s9',f'אבטחה: {len(bad_)} קבצים של החבילות המותקנות השתנו מאז ההתקנה')
def ai_cloud(): return ES('aisuper',True) and (os.path.exists(AIB.key_path) or bool(os.environ.get('ANTHROPIC_API_KEY')))          # a key for the paid AI is there to be spent
def security_rows():
    return SEC.rows(HOME,list(live_accts()),ai_on=ai_cloud(),packages=B5['s9'],days=float(POL.param('security.attest_days',conf)),grace=float(POL.param('security.grace_days',conf)),
                    uncovered=[n_ for n_,m_ in list(MARG.items()) if (m_.st or {}).get('stage')=='live'])
def security_view():
    if EN('security')=='off': return dict(ok=True,on=False,rows=[])
    o_=SEC.load(HOME); L_=live_accts()
    return dict(ok=True,on=True,act=EN('security_act'),statement=SEC.STATEMENT,rows=[dict(name=a_,ok=b_,detail=c_,fix=d_,**({'covered':False} if c_.startswith(SEC.NOT_COVERED) else {})) for a_,b_,c_,d_ in security_rows()],
                accounts=[dict(acct=n_,live=n_ in L_,attested=SEC.attested(HOME,n_,days=float(POL.param('security.attest_days',conf)),o=o_)[1],ok=SEC.attested(HOME,n_,days=float(POL.param('security.attest_days',conf)),o=o_)[0],btc_only=n_ in o_['btc_only'],answers=o_['answers'].get(n_) or {},
                               told=(SECT.st.get(n_) or {}).get('told') or {}) for n_ in ACCTS],last=B5.get('s3'),error=B5.get('s3_err'),move=SEC.s4(CFG))
def security_act(b):
    """the owner's click on the control page: a statement (attest, btc_only, ai_cap), an answer to "was this you?", or moving the credentials to secrets/"""
    op_=str(b.get('op') or ''); a_=str(b.get('acct') or 'main')
    if EN('security')=='off': return dict(ok=False,error='בדיקות האבטחה כבויות')
    if op_ in ('attest','btc_only') and a_ not in ACCTS: return dict(ok=False,error='אין חשבון כזה')
    if op_=='attest': SEC.attest(HOME,a_); r_=dict(ok=True,note='נרשם. הבוט ישאל שוב בעוד 90 יום או כשהמפתח יוחלף')
    elif op_=='btc_only': SEC.attest(HOME,a_,btc_only=bool(b.get('on'))); r_=dict(ok=True,note='נרשם')
    elif op_=='ai_cap': SEC.attest(HOME,a_,kind='ai_cap'); r_=dict(ok=True,note='נרשם')
    elif op_=='answer':
        if a_ not in ACCTS or not SEC.answer(HOME,a_,b.get('asset'),b.get('who')): return dict(ok=False,error='תשובה לא מוכרת')
        r_=dict(ok=True,note=SEC.REVOKE if b.get('who')=='not_me' else 'נרשם: פעילות בנכס הזה תופיע מעכשיו בסיכום היומי בלבד')
    elif op_=='move':
        c_=CFL.page(CFG)
        if not isinstance(c_,dict): return dict(ok=False,error='config.json לא נקרא, יש בו טעות; לא הועבר דבר. תקן את הקובץ, הפעל את הבוט מחדש ונסה שוב')
        n_={k_:c_.get(k_) for k_ in ('telegram_token','telegram_chat_id') if c_.get(k_)}; h_=(c_.get('ops') or {}).get('heartbeat_url')
        if h_: n_['heartbeat_url']=h_
        if not n_: return dict(ok=True,note='אין מה להעביר')
        SEC.ops_save(HOME,n_)
        if any(SEC.ops_load(HOME).get(k_)!=v_ for k_,v_ in n_.items()): return dict(ok=False,error='הכתיבה ל-secrets לא אומתה; config.json לא השתנה')
        for k_ in ('telegram_token','telegram_chat_id'):
            if k_ in n_: c_[k_]=''
        if h_: c_['ops']['heartbeat_url']=''
        AIO.write_json(CFG,c_,fsync=True,indent=1); CFL.fresh(CFG,f'{HOME}/{CFL.KEEP}'); SEC.ops_merge(HOME,conf); r_=dict(ok=True,note=f'{len(n_)} פרטי גישה עברו ל-secrets/ops.json')
    else: return dict(ok=False,error='פעולה לא מוכרת')
    override_note(a_,'security',dict(op=op_,on=b.get('on'),asset=b.get('asset'),who=b.get('who')),r_); return r_
def hold_lifts(op_,k_):
    """would this answer really lift something now: the monitor's hold on new buys (enforce.dq 'on') or the freeze of what raises risk (enforce.slo_freeze 'on')"""
    if op_=='dq_ok': return EN('dq')=='on' and any(x_['key']==k_ for x_ in DQX.held())
    return EN('slo')!='off' and EN('slo_freeze')=='on' and (k_ in SLOX.st['frozen'] or any(i_['key']==k_ and i_.get('need') and not i_.get('action') for i_ in SLOX.st['incidents']))
def slo_act(b):
    """the owner's answer to an alarm: dealt with (ack), a postmortem with its action (postmortem), or "the data is right" (dq_ok)"""
    op_=str(b.get('op') or ''); k_=str(b.get('key') or ''); t_=str(b.get('text') or '').strip()
    if op_ in ('dq_ok','ack','postmortem') and hold_lifts(op_,k_) and not consent_ok('hold_release',b): return dict(ok=False,error=consent_err('hold_release'),need_confirm=True)
    if op_=='dq_ok': r_=dict(ok=DQX.ack(k_))
    elif op_=='postmortem' and len(t_)<5: return dict(ok=False,error='צריך לכתוב מה הפעולה')
    elif op_ in ('ack','postmortem'): r_=dict(ok=bool(SLOX.act(k_,t_)))
    else: return dict(ok=False,error='פעולה לא מוכרת')
    if not r_['ok']: r_['error']='לא נמצא'
    override_note('*','slo_act',dict(op=op_,key=k_,text=t_[:200]),r_); return r_
def sec_live_on(bot):
    """S1 at a new real-money activation: written down (a record until the enforced states are in: ENFORCE_NOT_YET)"""
    if EN('security')=='off' or bot.st.get('mode')=='live': return
    ok_,why_=SEC.attested(HOME,bot.name,days=float(POL.param('security.attest_days',conf)))
    if not ok_: sec_would(bot,'would_sec_refuse',f'אבטחה (צל): הפעלת כסף אמיתי הייתה נדחית: {why_}','refuse'); sec_note('s1:'+bot.name,f'אבטחה: כסף אמיתי הופעל בחשבון {bot.name} בלי אישור הרשאות המפתח')
def agg_view():
    """O15: the account in numbers without a unit (nothing here says how much money there is), for the export"""
    out_=[]
    for n_,b_ in list(ACCTS.items()):
        try:
            s_=b_.status or {}; eq_=float(s_.get('equity') or 0); px_=float(S.get('price') or 0); sh_=lambda q_: None if not eq_ or not px_ else round(float(q_ or 0)*px_/eq_,2)
            out_.append(dict(account=len(out_)+1,mode=b_.st.get('mode'),exposure=sh_((b_.st.get('core') or {}).get('btc')),harvest_share=sh_(sum(float(l_.get('q') or 0) for l_ in (((b_.st.get('harvest') or {}).get('real') or {}).get('lots') or []))),
                             pnl_pct=None if s_.get('pnl_pct') is None else round(float(s_['pnl_pct']),1),orders=len(b_.st.get('orders') or {}),halts=[h_.get('kind') for h_ in (b_.st.get('halts') or [])],pauses=sorted(b_.st.get('pauses') or {})))
        except Exception: out_.append(dict(account=len(out_)+1,error=True))
    return dict(accounts=out_,note='יחסים, אחוזים ומספרי פריטים בלבד')
def b5_view(): return dict(budget=SLOX.view() if EN('slo')!='off' else None,freeze_mode=EN('slo_freeze'),drills=DRL.view(HOME),dq=dict(mode=EN('dq'),**DQX.view(),error=DQL['err']),feed=feed_view())
def b5_tasks():
    """the minute tasks of S2D, each on its own (ops_call)"""
    for n_,f_ in (('b5 switches',b5_apply),('slo digest',slo_digest),('restore drill',drill_tick),('forward data',forward_tick),('security',security_tick)):
        try: ops_call(n_,f_)
        except Exception: log(n_,traceback.format_exc()[-300:])
def stall_exit(why):
    """V0.06: the stall guard's exit: a Telegram message first (sent directly, with a short timeout: the queue thread dies with the process),
    a line in state/stall.jsonl, then exit so START_WINDOWS.cmd starts the bot again"""
    log('stall:',why,'restarting')
    try:
        with open(f'{HOME}/state/stall.jsonl','a',encoding='utf-8') as f_: f_.write(json.dumps(dict(t=time.strftime('%Y-%m-%d %H:%M:%S',time.gmtime()),why=why,phase=S.get('phase'),decision_time=S.get('decision_time')),ensure_ascii=False)+'\n')
    except Exception: pass
    if ES('stall_tg',True) and conf.get('telegram_token') and conf.get('telegram_chat_id'):
        try:
            t_=threading.Thread(target=tg_send,args=(f'⚠️ הבוט נתקע ומופעל מחדש: {why}. הפקודות בבורסה נשארות; פקודות ממתינות של הליבה פוקעות לבד (GTD).',),daemon=True); t_.start(); t_.join(8)
        except Exception: pass
    try: flush_rec()
    except Exception: pass
    time.sleep(2); os._exit(2)
def mark_run_start():
    """V0.11 stage 1 (FB-10, engine_safety.uptime_v2): one line per start of this process (state/engine_starts.csv), with the process's start
    time (STARTED), written in main() before the pulse thread writes the run's first beat. The uptime calls a gap 'not running' when a start
    lies in it (or up to 2 minutes after it); until this fix mainloop wrote the time it reached after loading the whole minute history, the
    backfill and the gap fill (minutes on a 4 GB PC), after the new run's first beats, and a normal restart read as 'ran without a beat'."""
    if ES('uptime_v2',True): OPS.mark_start(HOME,now=STARTED)
HBL={'t':None,'th':None,'late':None}       # V0.11 (S0-27): when heartbeat_loop last moved on (its pass began, a task returned: _hbl_moved), its thread, and since when the pulse said it is late
def pulse_loop(every_s=60):
    """V0.11 (S0-27, engine_safety.hb_pulse, default on): the heartbeat line (state/heartbeat.csv: the guardian and the install finder read it)
    from a thread that does nothing else. Until V0.11 heartbeat_loop wrote it between its ~10 minute tasks, so one slow task (an executor's
    lock held across CEX.IO calls, the network, a file) stopped the heartbeat, and the guardian cancelled the resting buys of a healthy engine.
    It also watches heartbeat_loop itself (hbl_watch), whose hang the heartbeat no longer shows. Off: heartbeat_loop writes it (V0.10)."""
    while True:
        if ES('hb_pulse',True):
            OPS.heartbeat(HOME)
            try: hbl_watch()
            except Exception: pass
        time.sleep(every_s)
def _stack_of(th):
    try:
        fr_=sys._current_frames().get(th.ident) if th is not None else None
        return ''.join(traceback.format_stack(fr_)[-6:])[-800:] if fr_ is not None else ''
    except Exception: return ''
def hbl_watch(now=None):
    """V0.11 (S0-27): heartbeat_loop runs the stall guard, governance, the liveness and twin checks; with the pulse on, its hang no longer
    stops the heartbeat. Said once (the log with its stack, Telegram) when it has not moved on for engine_safety.hb_loop_alert_s (600 s: since
    its pass began, or a minute task returned or was waited out, _hbl_moved), and once when it moves again. Returns 'late' while it is."""
    now=time.time() if now is None else now; t_=HBL.get('t')
    if t_ is None: return None
    if now-t_>float(ES('hb_loop_alert_s',600) or 600):
        if HBL.get('late') is None:
            HBL['late']=t_; log('heartbeat loop stuck',f'{now-t_:.0f}s',_stack_of(HBL.get('th')))
            alert('engine',f"⚠️ לולאת משימות הרקע של המנוע לא התקדמה {int((now-t_)/60)} דקות: שומר התקיעה, הממשל, בדיקת החיות ובדיקת התאומים לא רצים עכשיו. הדופק ממשיך להיכתב.")
        return 'late'
    if HBL.get('late') is not None: HBL['late']=None; log('heartbeat loop moving again'); tg('✅ לולאת משימות הרקע של המנוע חזרה לרוץ.')
    return None
OPST={}                                     # V0.11 (S0-27): the minute tasks' threads (ops_call): name -> thread, start, limit, stuck, calls
def _hbl_moved():
    """V0.11 (S0-27): heartbeat_loop moved on (a minute task returned, or its wait ran out): hbl_watch measures from here. Until this a pass
    that waited out several tasks stuck at once (60 s, then up to ops_task_limit_s for each of its 7 tasks) passed hb_loop_alert_s and was told as stuck"""
    if HBL.get('th') is threading.current_thread(): HBL['t']=time.time()
def _ops_stuck(name,r_):
    r_['stuck']=True; log('ops task stuck',name,f"{time.time()-r_['t']:.0f}s",_stack_of(r_.get('th')))
    alert('engine',f"⚠️ משימת הרקע '{name}' לא חזרה אחרי {time.time()-r_['t']:.0f} שניות. הדופק ושאר המשימות ממשיכים; היא לא תורץ שוב עד שתחזור.")
def ops_call(name,fn,*a,quiet=False):
    """V0.11 (S0-27, engine_safety.ops_isolated, default on): one minute task of heartbeat_loop, in a thread of its own, waited for at most
    engine_safety.ops_task_limit_s (120 s). A task whose last call has not returned is not called again (the loop goes on without it); past its
    limit it is said once (the log with its stack, Telegram, OPST for the page), and once more when it returns. Its exception is logged under
    its name (quiet: not at all, as V0.10 did for that task). Off: called inline and its exception goes to the caller (V0.10), unless a copy
    started while the switch was on has not returned yet (then it is not run beside it)."""
    r_=OPST.get(name)
    if not ES('ops_isolated',True):
        if r_ and r_['th'].is_alive(): return None
        try: return fn(*a)
        finally: _hbl_moved()
    now=time.time()
    if r_ and r_['th'].is_alive():
        if not r_.get('stuck') and now-r_['t']>r_['limit']: _ops_stuck(name,r_)
        return None
    if r_ and r_.get('stuck'): log('ops task returned',name,f"{now-r_['t']:.0f}s"); tg(f"✅ משימת הרקע '{name}' חזרה.")
    try: lim=float(ES('ops_task_limit_s',120) or 120)
    except Exception: lim=120.
    def body():
        try: fn(*a)
        except Exception:
            if not quiet: log(name,traceback.format_exc()[-300:])
    th=threading.Thread(target=body,name='ops_'+name,daemon=True); OPST[name]=dict(th=th,t=now,limit=lim,stuck=False,n=(r_ or {}).get('n',0)+1)
    th.start(); th.join(lim); _hbl_moved()
    if th.is_alive() and not OPST[name].get('stuck'): _ops_stuck(name,OPST[name])
    return None
def _twins_perf(): twins_tick(); perf_restart_auto()
def ops_view():
    """V0.11 (S0-27): the minute tasks (running, seconds since their last start, stuck, calls) and heartbeat_loop's pass, for the page"""
    out={n_:dict(running=r_['th'].is_alive(),since=round(time.time()-r_['t']),stuck=bool(r_.get('stuck')),n=r_.get('n')) for n_,r_ in list(OPST.items())}
    if HBL.get('t') is not None: out['_heartbeat_loop']=dict(since=round(time.time()-HBL['t']),late=HBL.get('late') is not None)
    return out
def heartbeat_loop():
    nb=0; no_=0
    while True:
        HBL.update(t=time.time(),th=threading.current_thread())       # V0.11 (S0-27): this pass began (the pulse watches it)
        if not ES('hb_pulse',True): OPS.heartbeat(HOME)                 # V0.11 (S0-27): with engine_safety.hb_pulse on, pulse_loop writes it
        time.sleep(60)
        try:
            if ES('liveness_watch'): ops_call('liveness',lambda: LVW.step(STARTED,off=liveness_off()))
        except Exception: log('liveness',traceback.format_exc()[-300:])
        if time.time()>no_: no_=time.time()+600; threading.Thread(target=scan_others,daemon=True).start()
        if CUR and not OPPS['busy'] and OPPS['day']!=CUR.get('day') and time.time()-STARTED>300:
            JOBS.thread('opps',opps_job,wait=1800)
        if time.time()>nb and time.time()-STARTED>600 and not TL.BACKUP_CFG.get('sure',True):      # V0.11 F4 (FB-17): backup.sure has its own loop (backup_loop)
            nb=time.time()+3600
            if ES('backup_in_jobs',True): JOBS.thread('auto_backup',auto_backup_job,wait=600,tries=0)       # V0.06: in its own slot; it held the heartbeat (and the stall guard) while it zipped
            else:
                try:
                    r_=TL.auto_backup(HOME,PKG)
                    if r_: log('auto backup',r_)
                except Exception as e: log('auto backup failed',type(e).__name__)
        # V0.11 (S0-27, engine_safety.ops_isolated): each task in its own thread with a limit (ops_call); off: inline, as V0.10
        try: ops_call('ops_ping',ops_ping,quiet=True)
        except Exception: pass
        try: ops_call('governance',gov_tick)
        except Exception: log('governance',traceback.format_exc()[-300:])
        try: ops_call('trail',trail_tick,quiet=True)            # V0.11 stage 1 (MB1A, T4): the manifest, once an hour (a record)
        except Exception: pass
        try: ops_call('venue meta',venue_meta_daily,quiet=True)
        except Exception: pass
        try: ops_call('venue watch',venue_watch_hourly)          # V0.11 stage 2 (S2B, X4): L2b, L2c, L3 from keyless public endpoints (records and alerts only)
        except Exception: pass
        try: ops_call('venue health',venue_health_hourly)
        except Exception: log('venue health',traceback.format_exc()[-300:])
        try: ops_call('twins',_twins_perf,quiet=True)      # twins_tick(); perf_restart_auto()
        except Exception: pass
        h_=time.strftime('%Y-%m-%d %H',time.gmtime())
        if AISX['h']!=h_ and time.time()-STARTED>900 and ES('aisuper',True):
            AISX['h']=h_; JOBS.thread('aisuper',aisuper_job,wait=600,tries=0)
        try: b5_tasks()                          # V0.11 stage 2 (S2D): the digest, the drill, the retention alarms, the security checks
        except Exception: pass
        try: ops_call('slo',slo_daily)
        except Exception: log('slo',traceback.format_exc()[-300:])
        try:
            # stall guard: no 5-minute bar processed for 45 minutes while running means something hangs; exit so START_WINDOWS.cmd restarts
            with L: dtm=S.get('decision_time'); ph=S.get('phase'); ltt=S.get('last_trade_time')
            # only when trades still arrive (so the internet works) but the decision loop does not move
            if dtm and ph=='פעיל' and ltt and time.time()-ltt<300 and time.time()-STARTED>3600 and (dt.datetime.now(dt.timezone.utc)-dt.datetime.fromisoformat(dtm).replace(tzinfo=dt.timezone.utc)).total_seconds()>2700:
                stall_exit('לא עובד נר חדש כבר 45 דקות (המסחר ממשיך להגיע, אבל לולאת ההחלטות לא זזה)')
            # V0.06: a daily preparation that hangs (the phase stays 'preparing' for 45 minutes) is a stall too (9.9.24 saw 141-334 s; 45 min is a hang)
            if ES('stall_prep',True):
                if PHT.get('ph')!=ph: PHT.update(ph=ph,t=time.time())
                if str(ph or '').startswith('מכין') and time.time()-PHT['t']>2700 and time.time()-STARTED>3600: stall_exit('ההכנה היומית תקועה 45 דקות')
        except Exception: pass
SF={}; SFN={}
def stage_fail(name,trace,money=False,where=None,he=None):
    """9.9.2: one part of the bar failed. Logged with its trace, shown on the page, and sent to Telegram (the real-money path at once,
    a paper account when it fails 3 bars in a row), instead of only a line in the log. 9.9.3: 'pre_money' = the bar failed before the
    plan for real money was made (where = the last stage that finished); it is alerted as a money-path failure. V0.11 (S0-13..S0-16): he = what
    the page and the message say instead of "the plan was not built" (a safety part failed and the plan was built with its block in place)."""
    SF[name]=trace[-600:]; SFN[name]=SFN.get(name,0)+1; log('bar part failed',name,trace[-600:])
    set_(error=he if he else (f'חלק מהנר נכשל: {name}' if not money else 'התוכנית לכסף האמיתי לא נבנתה בנר הזה (המבצע ממתין לתוכנית חדשה)'))
    try: CYC.setdefault('fails',{})[name]=trace.strip().splitlines()[-1][:300]
    except Exception: pass
    pre_=f'כשל לפני נתיב הכסף (אחרי השלב {where or "תחילת הנר"}): ' if name=='pre_money' else ''
    if (money and (SFN[name] in (1,3) or SFN[name]%12==0)) or (not money and SFN[name] in (3,30,300)): ((lambda t_: alert('engine',t_)) if money else tg)((('⚠️ '+he+': ' if he else '⚠️ התוכנית לכסף האמיתי לא נבנתה: ')+pre_ if money else f'⚠️ חשבון הנייר {name} נכשל {SFN[name]} נרות: ')+trace.strip().splitlines()[-1][:200])
import decisions as DCL
DLOG=[None]; CYC={}; MPA={'t':0}
def cycle_start(bar):
    """9.9.3 (stage 2.1/2.2): a new decision cycle: its id (in every plan of this bar), and the clock of its stages."""
    t_=time.time(); CYC.clear(); CYC.update(id=f"{time.strftime('%Y%m%dT%H%MZ',time.gmtime(bar))}-{_secrets.token_hex(3)}",bar=int(bar),t0=t_,tl=t_,stages={},fails={},last_stage=None)
    if ES('slo_v2',True):          # V0.11 F3 (FB-12): each stage's CPU time in this thread too; wall minus CPU is the time the step waited
        c_=time.thread_time(); CYC.update(cpu={},ct=c_,ct0=c_)
        try: CYC['free_mb']=HLT.memory().get('free_mb')
        except Exception: pass
        try: applied_close()
        except Exception: log('plan applied record',traceback.format_exc()[-300:])
def tk(name):
    """The seconds since the previous stage ended, kept as this stage's time."""
    try: n_=time.time(); CYC['stages'][name]=round(CYC['stages'].get(name,0.)+n_-CYC['tl'],3); CYC['tl']=n_; CYC['last_stage']=name
    except Exception: pass
    if 'ct' in CYC:
        try: c_=time.thread_time(); CYC['cpu'][name]=round(CYC['cpu'].get(name,0.)+c_-CYC['ct'],3); CYC['ct']=c_
        except Exception: pass
def money_path_done(bar,ok):
    """How long the money path took this bar (from the start of the bar's work to the plans delivered), and an alert over the limit
    (engine_safety.money_path_alert_s, default 60 s; at most one message an hour)."""
    n_=time.time(); CYC['money_s']=round(n_-CYC.get('t0',n_),2); CYC['lag_s']=round(n_-(bar+60),1); CYC['money_ok']=bool(ok)
    if 'ct0' in CYC: CYC['money_cpu_s']=round(time.thread_time()-CYC['ct0'],2)       # V0.11 F3 (FB-12)
    try:
        cid_=CYC.get('id')         # F3 fix round (jobs.research_hold_apply_s): research stays paused until the executors applied this bar's plans
        c_=HLT.money_end(applied_fn=(lambda: plans_applied(cid_)) if cid_ else None)      # V0.11 F3 (FB-13): research goes on; what it did meanwhile goes in the decision record
        if c_ is not None: CYC['contention']=c_
    except Exception: pass
    lim=float(ES('money_path_alert_s',60) or 0)
    if lim>0 and CYC['money_s']>lim:
        sl_=sorted(CYC.get('stages',{}).items(),key=lambda x:-x[1])[:3]; log('money path slow',CYC['money_s'],sl_)
        if n_-MPA['t']>3600:
            MPA['t']=n_; tg(f"⚠️ נתיב הכסף לקח {CYC['money_s']:.0f} שניות בנר {time.strftime('%H:%M',time.gmtime(bar))} UTC (המגבלה {lim:.0f}). השלבים האיטיים: "+', '.join(f'{k_} {v_:.0f} ש\'' for k_,v_ in sl_))
def plans_applied(cid):
    """V0.11 F3 fix round: True when every account that trades (live or shadow) and holds this cycle's plan has applied it (S0-16: its
    executor's st['applied']); research waits for it after the money step (health.money_end, at most jobs.research_hold_apply_s)"""
    for n_,b_ in list(ACCTS.items()):
        try:
            if getattr(b_,'stop',False): continue                # an executor that was stopped never applies: not waited for (the hold would last its whole limit every bar)
            if (b_.st.get('mode') or 'off') in ('live','shadow') and (b_.plan or {}).get('cycle_id')==cid and (b_.st.get('applied') or {}).get('cycle')!=cid: return False
        except Exception: continue
    return True
def plan_brief(p,mode=None):
    p=p or {}; tw=p.get('twin') or {}; b_=tw.get('bid') or {}; sh=p.get('short')
    return dict(t=p.get('t'),cycle_id=p.get('cycle_id'),mode=mode,core_target=tw.get('core_target',p.get('core_target')),v7_target=tw.get('v7_target'),decision_day=tw.get('decision_day'),
                ai=bool(tw.get('ai')),value=tw.get('value'),bid=dict(state=b_.get('state'),level=b_.get('level'),notional=b_.get('notional')) if b_ else None,gate=tw.get('gate'),
                swing=p.get('swing'),short_window=(sh or {}).get('window') if isinstance(sh,dict) else p.get('window'),dq_blocked=[x.get('k') for x in ((p.get('dq') or {}).get('blocked') or [])],
                risk={k_:(p.get('risk') or {}).get(k_) for k_ in ('block_entries','size_factor','max_buy_usd','why')} if isinstance(p.get('risk'),dict) else None,
                alloc_would=(p.get('alloc') or {}).get('would_cap') if isinstance(p.get('alloc'),dict) else None,
                **({'parts':{k_:v_ for k_,v_ in p['parts'].items() if v_!='ok'}} if isinstance(p.get('parts'),dict) else {}))      # V0.11 (S0-13): the parts not 'ok'
class PaceSkip(Exception): pass
PACE={'ema':None,'last':{},'mode':'every bar'}
PXD={}                     # V0.06: the last daily run of each paper account (D, V3, V4; V0.11: V5 and V6), marked to the price on the bars in between
PPR={'pr':None,'n':0}      # V0.06: the number of the daily preparation (a new pr object = a new preparation)
def paper_prep(pr):
    """V0.06: a new pr object is a new preparation (PPR['n'] counts them; mainloop's pday_). V0.11 (B6 fix round, engine_safety.pace_skip_prep,
    default on): a new preparation drops the paper accounts' last runs (PXD: D, V3, V4, V5, V6), so between the daily runs each is marked to
    the price only from a run of THIS preparation; one that failed on the preparation's first bar is run again on the next bars and reported
    (stage_fail), as one that never ran in this process. V0.10 (and B6) marked it all day from the holdings of the preparation before, with
    no retry. Off = V0.10."""
    if PPR['pr'] is not pr:
        PPR['pr']=pr; PPR['n']+=1
        if ES('pace_skip_prep',True):
            for k_ in ('d','v3','v4','v5','v6'): PXD.pop(k_,None)
def pace_note(total_s):
    """9.9.17: how long a bar takes on THIS computer (a moving average over about 12 bars), and what follows from it. Nothing about the
    money path changes with it: only how often the paper control accounts are recomputed. A fast computer runs everything every bar."""
    e_=PACE['ema']; PACE['ema']=float(total_s) if e_ is None else .85*e_+.15*float(total_s)
    PACE['mode']='every bar' if PACE['ema']<90 else ('every 15 minutes' if PACE['ema']<150 else 'every hour')
def pace_due(name,bar,day=None):
    """True when a paced part should run on this bar: always on a fast computer or with engine_safety.pace off; else every 3rd or 12th bar.
    V0.06 (engine_safety.paper_daily, default on): with `day` (the number of the daily preparation) a paper account runs once per preparation:
    the first bar after it (and after a same-day re-preparation), and is marked to the price on the other bars. Its decisions are daily."""
    if day is not None and ES('paper_daily'):
        dd_=PACE.setdefault('day',{})
        if dd_.get(name)!=day: dd_[name]=day; PACE['last'][name]=bar; return True
        return False
    if not ES('pace'): return True
    every_={'every bar':1,'every 15 minutes':3,'every hour':12}[PACE['mode']]; last_=PACE['last'].get(name)
    if every_==1 or last_ is None or bar-last_>=every_*300-1: PACE['last'][name]=bar; return True
    return False
APD={'prev':None,'days':None}       # V0.11 F3 (FB-12): the last cycle whose plans wait to be applied, and the day tallies (state/applied_slo.json)
def applied_days():
    if APD['days'] is None:
        d_=rjson(f'{HOME}/state/applied_slo.json',{}) or {}; APD['days']=d_ if isinstance(d_,dict) else {}
    return APD['days']
def applied_open():
    """V0.11 F3 (FB-12, engine_safety.slo_v2): at the end of a bar, the accounts that trade (live or shadow) wait for this cycle's plan to be
    applied by their executor (S0-16: st['applied'] holds the last cycle a step applied and when). Measured from the bar's close (bar + 60 s)."""
    if not CYC.get('id') or CYC.get('bar') is None: return
    acc_={n_:None for n_,b_ in list(ACCTS.items()) if (b_.st.get('mode') or 'off') in ('live','shadow')}
    if not acc_: APD['prev']=None; return
    APD['prev']=dict(id=CYC['id'],end=int(CYC['bar'])+60,accts=acc_); applied_look(APD['prev'])
def applied_look(p_):
    for n_ in list(p_['accts']):
        if p_['accts'][n_] is not None: continue
        b_=ACCTS.get(n_); a_=(b_.st.get('applied') or {}) if b_ else {}
        if a_.get('cycle')==p_['id'] and a_.get('t') is not None: p_['accts'][n_]=round(max(0.,float(a_['t'])-p_['end']),1)
def applied_close():
    """at the start of the next bar: the previous cycle's plans are applied by now or were not (a miss); tallied per UTC day and account"""
    p_=APD.get('prev'); APD['prev']=None
    if not p_: return
    applied_look(p_)
    try: slo_bar(p_)                     # V0.11 S2D (X3 (b))
    except Exception: log('slo bar',traceback.format_exc()[-300:])
    D_=applied_days(); d_=time.strftime('%Y-%m-%d',time.gmtime(p_['end']-60))
    for n_,lat_ in p_['accts'].items():
        r_=D_.setdefault(d_,{}).setdefault(n_,dict(bars=0,applied=0,in60=0,lat=[]))
        r_['bars']+=1
        if lat_ is not None:
            r_['applied']+=1; r_['lat']=(r_.get('lat') or [])[-400:]+[lat_]
            if lat_<=60: r_['in60']+=1
    for k_ in sorted(D_)[:-8]: D_.pop(k_,None)
    try: wjson(f'{HOME}/state/applied_slo.json',D_)
    except Exception: pass
def applied_day(d_):
    """one day's share of bars whose plan was applied within 60 s, per account that traded: {acct: dict(bars, applied, in60, pct60, p95_s)}"""
    out_={}
    for n_,r_ in ((applied_days().get(d_) or {}).items()):
        L_=sorted(float(x_) for x_ in (r_.get('lat') or [])); b_=int(r_.get('bars') or 0)
        out_[n_]=dict(bars=b_,applied=int(r_.get('applied') or 0),in60=int(r_.get('in60') or 0),pct60=round(100.*int(r_.get('in60') or 0)/b_,1) if b_ else None,
                      p50_s=L_[len(L_)//2] if L_ else None,p95_s=L_[min(len(L_)-1,int(.95*(len(L_)-1)+.5))] if L_ else None)
    return out_
def cycle_end(status,err=None):
    """One line of the decision record for this bar (state/decisions/YYYY-MM.jsonl, hash chain; engine_safety.decision_log)."""
    try: HLT.money_end()                               # V0.11 F3: a bar that failed before its plans still ends the money step for research
    except Exception: pass
    if ES('slo_v2',True):
        try: applied_open()
        except Exception: log('plan applied record',traceback.format_exc()[-300:])
    if not ES('decision_log') or not CYC.get('id'): return
    if DLOG[0] is None: DLOG[0]=DCL.DecisionLog(HOME,fsync=bool(ES('fsync_writes')))
    tw=((LVB.plan or {}).get('twin') or {}) if LVB else {}
    plans={}
    for n_,b_ in list(ACCTS.items()):
        if (b_.plan or {}).get('cycle_id')==CYC['id']: plans[n_]=plan_brief(b_.plan,b_.st.get('mode'))
    for n_,mb_ in list(MARG.items()):
        if (mb_.plan or {}).get('cycle_id')==CYC['id']: plans[n_]=plan_brief(mb_.plan,mb_.st.get('stage'))
    rec=dict(cycle_id=CYC['id'],bar=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime(CYC['bar'])),status=status,stages=CYC.get('stages'),money_s=CYC.get('money_s'),lag_s=CYC.get('lag_s'),
             money_ok=CYC.get('money_ok'),total_s=round(time.time()-CYC['t0'],2),fails=CYC.get('fails') or {},dq=CYC.get('dq'),surprise=CYC.get('surprise'),
             risk=CYC.get('risk'),state={k_:(CYC.get('state') or {}).get(k_) for k_ in ('state','why','enforce')} if CYC.get('state') else None,
             v7_target=tw.get('v7_target'),ai_target=tw.get('core_target') if tw.get('ai') else None,one_target=tw.get('core_target') if tw.get('one') else None,one_stake=(tw.get('one') or {}).get('stake'),consensus=CNS.digest(CNB.get('board')),paper_v7_target=(S.get('v7') or {}).get('target'),px=S.get('price'),plans=plans,version=PKG)
    if err: rec['error']=str(err).strip().splitlines()[-1][:300]
    if CYC.get('parts'): rec['parts']=CYC['parts']                          # V0.11 (S0-13): which part of the plan was made, failed or is off
    if ES('slo_v2',True):          # V0.11 F3 (FB-12): the stages' CPU, the money step's CPU (money_s minus it waited), research during it, free memory
        for k_ in ('cpu','money_cpu_s','contention','free_mb'):
            if CYC.get(k_) is not None: rec[k_]=CYC[k_]
        try:
            pa_={n_:v_ for n_,v_ in ((APD.get('prev') or {}).get('accts') or {}).items()}
            if pa_: rec['applied_s']=pa_      # seconds from the bar's close to the executor's apply (None: not yet; the next bar closes it)
        except Exception: pass
    try:
        ap_={n_:(b_.st.get('applied') or {}).get('cycle') for n_,b_ in list(ACCTS.items()) if b_.st.get('mode') in ('live','shadow')}      # V0.11 (S0-16): the last plan each executor applied
        if ap_: rec['applied']=ap_
    except Exception: pass
    if ES('decision_meta',True): rec['code']=PKG; rec['cfg']=CFG_SHA      # V0.06: what code and which settings made this decision (as-of)
    try: pace_note(rec['total_s']); rec['pace']=PACE['mode']
    except Exception: pass
    DLOG[0].append(jclean(rec))
    try: ALLOC.save()                                                       # 9.9.3 batch C5: the allocator's last caps for the page
    except Exception: pass
def dq_record(m,q_off,bar,pr):
    """9.9.3 (stage 1.6): the data-quality record attached to every plan: the age and state of the price, the candles, funding, on-chain
    and the clock. 'blocked' lists what makes this bar's plan unfit to trade on (the executors pause new orders while it is not empty):
    a clock off by more than data.clock_pause_s (30 s), or candles older than data.dq_candles_max_s (900 s).
    V0.11 (S0-13, engine_safety.failclosed_parts): the parts that only inform (the price age, the candles' flat minutes and start fill,
    funding, on-chain) are each read in their own try: an error there is written in the record (errors, funding.error) and blocks nothing.
    In V0.10 a counter that only fills funding.complete raised out of the whole record, and the stale-candle pause went with it. Only the
    candle age can still raise (the bar then blocks new entries: dq_error, bar_safety); a clock check that raises is an entry-only block (k 'clock',
    the executor's dq_clock_entry_only: sales go on), as a clock found off is. Off = V0.10 (dq_record_v010)."""
    if not ES('failclosed_parts',True): return dq_record_v010(m,q_off,bar,pr)
    n_=time.time(); bl=[]; er_={}
    def part_(k_,f_,d_=None):
        try: return f_()
        except Exception as e_: er_[k_]=f'{type(e_).__name__}: {e_}'[:160]; return d_
    pa=part_('price',lambda: (None if not S.get('last_trade_rx') else round(n_-float(S.get('last_trade_rx')),1)))
    cn_=part_('clock',clock_now,time.time())       # the clock correction failing is the clock check's matter (below), not the candles'
    ca=round(cn_-(float(m.index[-1].timestamp())+60),1); cmax=float(DQF('dq_candles_max_s',900) or 0)
    if cmax>0 and ca>cmax: bl.append(dict(k='candles',why=f'הנר האחרון בנתונים בן {ca/60:.0f} דקות'))
    lim=float(DQF('clock_pause_s',30) or 0); off=None
    try: off=clock_offset()
    except Exception as e_:
        er_['clock']=f'{type(e_).__name__}: {e_}'[:160]
        if DQF('clock_check') and lim>0: bl.append(dict(k='clock',why=f'בדיקת שעון המחשב מול השרת נכשלה ({type(e_).__name__}): אין כניסות חדשות עד שהיא תעבוד'))
    if DQF('clock_check') and lim>0 and off is not None and abs(off)>lim:
        bl.append(dict(k='clock',why=f"שעון המחשב {'מקדים' if off<0 else 'מאחר'} ב-{abs(off):.0f} שניות מול השרת (מותר עד {lim:.0f}). סנכרן את השעון"))
    y_=pd.Timestamp.now(tz='UTC').normalize()-pd.Timedelta(days=1); ev=part_('funding',lambda: int(funding_counts().get(y_,0)))
    fu_=dict(day=str(y_.date()),events=ev,complete=None if ev is None else ev>=3,unknown_closes_gate=bool(DQF('funding_unknown_closes_gate')))
    if 'funding' in er_: fu_['error']=er_['funding']
    oc=part_('onchain',lambda: {k_:((pr or {}).get('onchain') or OCK.get('info') or {}).get(k_) for k_ in ('on','source','mode','last','age_days','why')},{})
    fo=S.get('data_fill') or {}
    fl_=part_('flat',lambda: int(MFL[0])); sf_=part_('start_fill',lambda: {k_:fo.get(k_) for k_ in ('holes','filled','still_missing')} if fo else None)
    out=dict(t=dt.datetime.now(dt.timezone.utc).isoformat()[:19],price=dict(age_s=pa,ws=S.get('ws')),
             candles=dict(last=str(m.index[-1])[:16],age_s=ca,official=q_off is None,official_why=q_off,flat_minutes=fl_,start_fill=sf_),
             funding=fu_,onchain=oc,clock=dict(offset_s=off,checked=bool(DQF('clock_check')),limit_s=lim),blocked=bl,ok=not bl)
    if er_: out['errors']=er_
    return out
def dq_record_v010(m,q_off,bar,pr):
    """V0.10's data-quality record (engine_safety.failclosed_parts off): one function, so an error in any part raises out of all of it."""
    n_=time.time(); bl=[]; lt=S.get('last_trade_rx'); pa=None if not lt else round(n_-float(lt),1)
    ca=round(clock_now()-(float(m.index[-1].timestamp())+60),1); cmax=float(DQF('dq_candles_max_s',900) or 0)
    if cmax>0 and ca>cmax: bl.append(dict(k='candles',why=f'הנר האחרון בנתונים בן {ca/60:.0f} דקות'))
    off=clock_offset(); lim=float(DQF('clock_pause_s',30) or 0)
    if DQF('clock_check') and lim>0 and off is not None and abs(off)>lim:
        bl.append(dict(k='clock',why=f"שעון המחשב {'מקדים' if off<0 else 'מאחר'} ב-{abs(off):.0f} שניות מול השרת (מותר עד {lim:.0f}). סנכרן את השעון"))
    y_=pd.Timestamp.now(tz='UTC').normalize()-pd.Timedelta(days=1); ev=int(funding_counts().get(y_,0))
    oc=(pr or {}).get('onchain') or OCK.get('info') or {}; fo=S.get('data_fill') or {}
    return dict(t=dt.datetime.now(dt.timezone.utc).isoformat()[:19],price=dict(age_s=pa,ws=S.get('ws')),
                candles=dict(last=str(m.index[-1])[:16],age_s=ca,official=q_off is None,official_why=q_off,flat_minutes=int(MFL[0]),start_fill={k_:fo.get(k_) for k_ in ('holes','filled','still_missing')} if fo else None),
                funding=dict(day=str(y_.date()),events=ev,complete=ev>=3,unknown_closes_gate=bool(DQF('funding_unknown_closes_gate'))),
                onchain={k_:oc.get(k_) for k_ in ('on','source','mode','last','age_days','why')},
                clock=dict(offset_s=off,checked=bool(DQF('clock_check')),limit_s=lim),blocked=bl,ok=not bl)
SURF=f'{HOME}/state/surprise.json'; SUR={'t':None,'loaded':False,'hk':None,'hc':None}
def surprise_now(m,bar):
    """9.9.3 (D1 hook): plan['surprise']: was the last 4-hour move below R53's 5% level, and when was the last such bar. 'active' is True
    within 24 hours of it. The executor uses it only with live.rules.surprise_bid_scale != 1 (default 1 = off)."""
    if not SUR['loaded']:
        SUR['loaded']=True
        try: SUR['t']=float(json.load(open(SURF,encoding='utf-8')).get('t') or 0) or None
        except Exception: SUR['t']=None
    k_=m.index[-1].floor('1h')
    if SUR['hk']!=k_: SUR['hc']=RGM.hourly(m.iloc[-24*60*820:]).iloc[:-1]; SUR['hk']=k_          # complete hours, once an hour
    hc=pd.concat([SUR['hc'],pd.Series([float(m.close.iloc[-1])],index=[m.index[-1]])])
    o=RGM.down_surprise(hc,4,.05); n_=float(bar+60)
    if o is None: return dict(down4h=False,active=False,t=SUR['t'],hours=24,why='אין מספיק היסטוריה')
    if o['down']:
        SUR['t']=n_
        try: wjson(SURF,dict(t=n_,at=time.strftime('%Y-%m-%d %H:%M',time.gmtime(n_)),z=o['z'],thr=o['thr'],ret_pct=o['ret_pct']))
        except Exception: pass
    act=SUR['t'] is not None and 0<=n_-SUR['t']<24*3600
    return dict(down4h=bool(o['down']),active=bool(act),t=SUR['t'],hours=24,z=o['z'],thr=o['thr'],ret_pct=o['ret_pct'],level_px=o['level_px'])
def c5_surprise(m,bar,sp_):
    """9.9.3 batch C5: the C3 field plan['surprise'] (its keys unchanged) plus the monitor's PITs and extremes (surprise.py)."""
    try:
        r62q=None
        with R99L: c_=R99['t'].get('r62_roll')
        if c_: r62q=c_[1]                                                    # the rolling R62 quantiles when the page computed them today; never computed here
        mon_=SPM.step(m,bar,r62q)
        if not mon_: return sp_
        o_=dict(sp_) if isinstance(sp_,dict) else dict(down4h=False,active=False,t=None,hours=24,why='הבדיקה של C3 לא רצה')
        o_.update(pit=mon_['pit'],extreme=mon_['extreme'],strong=mon_['strong'],vol_pct=mon_.get('vol_pct'),r53_sigma_1h_pct=mon_.get('r53_sigma_1h_pct')); return o_
    except Exception: log('surprise monitor',traceback.format_exc()[-300:]); return sp_
def quotes_now():
    """CEX.IO's last mid of every spot account that trades (live or shadow), for the market state's dislocation check."""
    out={}
    for n_,b_ in list(ACCTS.items()):
        try:
            if b_.st.get('mode') in ('live','shadow') and (b_.last_quote or {}).get('mid'): out[n_]=float(b_.last_quote['mid'])
        except Exception: pass
    return out
def risk_run(px,dq_=None,on_demand=False):
    """9.9.3 batch C5 (stage 5.1): the Risk Authority over every spot and margin account. On demand the decisions also go into the
    plans that are already there (plan['risk'], without changing when the plan arrived)."""
    if not RA.C('on'): return None
    rows=[RSK.read_spot(b_,px) for b_ in list(ACCTS.values())]+[RSK.read_margin(mb_,px) for mb_ in list(MARG.values())]
    out=RA.decide(rows,dq_,CYC.get('id'),on_demand=on_demand)
    if on_demand:
        for n_,b_ in list(ACCTS.items())+list(MARG.items()):
            d_=out['accounts'].get(n_)
            if d_ is None: continue
            try:
                with b_.lock: b_.plan=dict(b_.plan or {},risk=d_)
            except Exception: pass
    return out
def c5_daily():
    """Once a day: the measured correlations of the sleeves with the core (loop books) for the allocator."""
    d_=time.strftime('%Y-%m-%d',time.gmtime())
    if C5.get('corr_day')==d_: return
    C5['corr_day']=d_
    try: ALLOC.set_corr(ALCR.corr_from_books(LOOP.series,int(ALLOC.cfg.get('corr_min_days') or 30)))
    except Exception: log('allocator corr',traceback.format_exc()[-300:])
def safety_view():
    """The page 'בטיחות וסיכון': the Risk Authority, the allocator's caps, the market state, the surprise monitor, data quality and the
    decision record's last cycles."""
    try: dl_=(DLOG[0] or DCL.DecisionLog(HOME,fsync=False)).read(12)
    except Exception: dl_=[]
    cyc=[dict(cycle_id=r_.get('cycle_id'),bar=r_.get('bar'),status=r_.get('status'),money_s=r_.get('money_s'),fails=list((r_.get('fails') or {}).keys()),risk=r_.get('risk'),state=(r_.get('state') or {}).get('state'),
              dq_blocked=[(x or {}).get('k') for x in ((r_.get('dq') or {}).get('blocked') or [])],extreme=(r_.get('surprise') or {}).get('extreme'),
              plans={k_:dict(block=(v_.get('risk') or {}).get('block_entries'),f=(v_.get('risk') or {}).get('size_factor'),alloc_would=v_.get('alloc_would'),core_target=v_.get('core_target')) for k_,v_ in (r_.get('plans') or {}).items()}) for r_ in dl_][::-1]
    try: an_=ANG_view()
    except Exception: an_=None
    return dict(risk=RA.view(),alloc=ALLOC.view(),state=SMC.view(),surprise=SPM.view(),dq=CYC.get('dq') or S.get('dq'),cycles=cyc,analog=an_,
                flags=dict(risk_on=bool(RA.C('on')),dd_block=bool(RA.C('dd_block')),alloc_enforce=bool(ALLOC.cfg.get('enforce')),state_enforce=bool(SMC.cfg.get('enforce')),surprise_alert=bool(SPM.cfg.get('alert'))))
ANGX={'res':None,'store':None,'err':None}; ANGF=f'{HOME}/state/analog/now.json'
def analog_job(m):
    """9.9.3 batch C5 (proposal G): the similar-states context, once an hour as a heavy job (never in the money path). analog.py"""
    import analog as ANG
    try:
        if ANGX.get('store') is None: ANGX['store']=ANG.Store(HOME,log=log)
        HLT.research_checkpoint()                            # V0.11 F3 fix round (FB-13)
        r_=ANG.run(ANGX['store'],m); ANGX['res']=r_; ANGX['err']=None; wjson(ANGF,jclean(r_))
    except MemoryError: raise
    except Exception: ANGX['err']=traceback.format_exc()[-400:]; log('analog',ANGX['err'])
def ANG_view(full=False):
    r_=ANGX.get('res')
    if r_ is None:
        try: r_=json.load(open(ANGF,encoding='utf-8'))
        except Exception: r_=None
    if r_ is None: return dict(label='הקשר בלבד: לא עבר מבחן (H1-H5 נכשלו)',ready=False,on=bool(cfgv('analog','on',True)),error=ANGX.get('err'),note='המצבים הדומים מחושבים פעם בשעה; בהפעלה הראשונה בניית הנתונים לוקחת כמה דקות')
    if full: return dict(r_,ready=True,error=ANGX.get('err'))
    h_=(r_.get('grids') or {}).get('hourly') or {}
    return dict(label=r_.get('label'),ready=True,made=r_.get('made'),at=h_.get('at'),distinct_days=h_.get('distinct_days'),d1=(h_.get('outcomes') or {}).get('1d'),error=ANGX.get('err'))
def bar_safety(m,q,bar,pr,px):
    """V0.11 (S0-13): step 0 of the bar, the lines mainloop ran inline in V0.10 (moved here unchanged): the data-quality record, the
    downside surprise, the market state and the Risk Authority, before the plans. Returns (dq, surprise, state, risk, parts): parts names
    each of the three safety parts 'ok', 'failed' or 'off'. V0.10 logged a failure and left the field out of the plan, which the executor
    reads as 'no restriction' (the stale-candle pause and the authority's entry block were lost, with no alert). engine_safety.failclosed_parts
    (default on): a failed data-quality check gives a plan that blocks new entries (dq_error: the executor treats it like the clock, so V7's
    sales, the take-profits and the exits go on), a failed market
    state blocks new cash while the state is enforced, a failed Risk Authority blocks new entries of every account (sales go on); each is a
    money-path alert (stage_fail). Off = V0.10 (logged only). The parts record is made either way."""
    fc_=bool(ES('failclosed_parts',True)); parts={}; dq_=None; sp_=None; lst_=lambda tb_: tb_.strip().splitlines()[-1][:160]
    try: dq_=dq_record(m,q,bar,pr); parts['dq']='ok'
    except Exception:
        tb_=traceback.format_exc(); log('data quality',tb_[-300:]); parts['dq']='failed'
        if fc_:
            dq_=dict(t=dt.datetime.now(dt.timezone.utc).isoformat()[:19],blocked=[dict(k='dq_error',why='בדיקת איכות הנתונים נכשלה: '+lst_(tb_))],ok=False,error=lst_(tb_))
            stage_fail('dq',tb_,money=True,he='בדיקת איכות הנתונים נכשלה בנר הזה: אין כניסות חדשות; מכירות ויציאות ממשיכות')
    try: sp_=surprise_now(m,bar)
    except Exception: log('surprise',traceback.format_exc()[-300:])
    CYC['dq']=dq_; CYC['surprise']=sp_; tk('dq')
    rk_=None; stx_=None; sp_=c5_surprise(m,bar,sp_); CYC['surprise']=sp_
    try: stx_=SMC.step(sp_,dq_,quotes_now(),px,ws_ok=S.get('ws')=='מחובר',cycle_id=CYC['id']); parts['state']='ok'
    except Exception:
        tb_=traceback.format_exc(); log('market state',tb_[-300:]); parts['state']='failed'
        if fc_ and bool((getattr(SMC,'cfg',None) or {}).get('enforce')):
            stx_=dict(state='unknown',enforce=True,exec=dict(max_cash_share=0.,state_he='לא ידוע'),why='מצב השוק לא חושב בנר הזה: '+lst_(tb_),failed=True)
            stage_fail('state',tb_,money=True,he='מצב השוק לא חושב בנר הזה (והוא נאכף): אין מזומן לקניות חדשות; מכירות ממשיכות')
    try: rk_=risk_run(px,dq_); parts['risk']='ok' if rk_ is not None else 'off'
    except Exception:
        tb_=traceback.format_exc(); log('risk authority',tb_[-300:]); parts['risk']='failed'
        if fc_:
            w_=['רשות הסיכון לא רצה בנר הזה ('+lst_(tb_)[:100]+'): אין כניסות חדשות']
            rk_=dict(on=True,groups={},failed=True,accounts={n_:RSK.clamp_decision(dict(block_entries=True,why=w_)) for n_ in list(ACCTS)+list(MARG)})
            stage_fail('risk',tb_,money=True,he='רשות הסיכון לא רצה בנר הזה: אין כניסות חדשות בשום חשבון; מכירות ויציאות ממשיכות')
    CYC['state']=stx_
    if fc_:
        try: CYC['risk']=RSK.Authority.brief(rk_) if rk_ and rk_.get('on') else None
        except Exception: CYC['risk']=None; log('risk brief',traceback.format_exc()[-300:])
    else: CYC['risk']=RSK.Authority.brief(rk_) if rk_ and rk_.get('on') else None
    tk('risk'); dq_=dq_attach(dq_); CYC['dq']=dq_             # V0.11 S2D (X1): after the state and the authority, which do not read it
    return dq_,sp_,stx_,rk_,parts
def money_trades():
    """V0.11 (S0-16): an account whose plan moves money or would: a spot account live or in shadow, a margin account in its live stage"""
    try: return any(b_.st.get('mode') in ('live','shadow') for b_ in list(ACCTS.values())) or any(mb_.st.get('stage')=='live' for mb_ in list(MARG.values()))
    except Exception: return True
def money_plans(m,pr,I_,F_,px,bar,extra_,rk_):
    """The real-money block of the bar (mainloop's lines, moved here unchanged in V0.11): a plan for every account, the failed ones alerted.
    Returns money_ok (False when the main account got no plan: the stall guard watches it). V0.11 (S0-16, engine_safety.simrt_money_fail):
    when the real-money twin (SIMRT) did not load, no plan can be made; V0.10 skipped the block and called the bar decided (money_ok True,
    decision_time set, no alert). Now, with an account that trades (live or shadow, or a margin account in its live stage), it is a failed
    money path with an alert, and decision_time is not set (the executors' plan-age pause then stops their new orders)."""
    money_ok=True
    if (ACCTS or MARG) and SIMRT is not None:
        try:
            bad_=live_plan(m,pr,I_,F_,px,bar,extra=extra_,risk=(rk_ or {}).get('accounts') if rk_ and rk_.get('on') else None) or []
            if bad_:
                stage_fail('live_plan','; '.join(f"{n_}: {t_.strip().splitlines()[-1][:160]}" for n_,t_ in bad_),money=True)
                money_ok=not any(n_=='main' for n_,_ in bad_)       # the stall guard watches the main account's plan
        except Exception: money_ok=False; stage_fail('live_plan',traceback.format_exc(),money=True)
    elif SIMRT is None and ES('simrt_money_fail',True) and money_trades():
        money_ok=False; stage_fail('live_plan','SIMRT: '+str(SIMRT_ERR[0] or 'not loaded'),money=True,he='התאום לכסף האמיתי (SIMRT) לא נטען: אין תוכנית לכסף האמיתי')
    return money_ok
def plan_parts(bar_parts=None):
    """V0.11 (S0-13, S0-15): plan['parts'], how complete this bar's plan is: the safety parts of the bar (bar_safety) and the parts of
    x28_extra (lessons, stamp, realizable; X28['parts']), each 'ok', 'failed', 'off' or 'stale', with as_of (when they were made). Each
    account's plan gets its own copy (live_plan_one adds alloc, hold and lab). A record for the executor and the decision record."""
    out=dict(bar_parts or {})
    try: out.update({k_:v_ for k_,v_ in (X28.get('parts') or {}).items()})
    except Exception: pass
    out['as_of']=round(time.time()); return out
def fail_counts_reset():
    for k_ in [k_ for k_ in SFN if k_ not in SF]: SFN[k_]=0                       # counts are of bars in a row
def mainloop():
    verify(); ensure_files()
    set_(phase='טוען היסטוריה'); log('loading history')
    m0=stream_base() if ES('stream_load',True) else None       # V0.11 F3 (FB-14): the files straight into the one buffer, without the full copies
    if m0 is None: m0=load_base(); log('loaded',len(m0)); m0=merge_base(m0)
    if os.path.exists(LIVE):
        a=pd.read_csv(LIVE); put([tuple(x) for x in a.itertuples(index=False,name=None)]); 
    with LOT: last=max(live) if live else int(m0.index[-1].timestamp())
    set_(phase='משלים פער נתונים')
    try: log('backfilled minutes',backfill(last+60)); persist()
    except Exception as e: set_(quality=f'השלמת הפער נכשלה ({type(e).__name__}), ממשיך ומנסה שוב'); log('backfill',type(e).__name__)
    if DQF('gap_backfill'):
        try:
            with LOT: hi_=max(live) if live else None
            if hi_ is not None:
                lo_=max(int(m0.index[-1].timestamp())+60,int(time.time())-int(float(DQF('gap_backfill_days',45) or 45)*86400))
                fo_=fill_gaps(lo_,int(hi_)); set_(data_fill=fo_); log('gap backfill',{k_:fo_[k_] for k_ in ('holes','minutes','filled','still_missing','calls')})
                if fo_['filled']: persist()
        except Exception as e: set_(quality=f'השלמת החורים נכשלה ({type(e).__name__})'); log('gap backfill',traceback.format_exc()[-300:])
    try:
        from cexapi import CexSpot as _CS
        b5_apply()                  # V0.11 S2D: the collectors' and the recorder's switches, before they start
        REC[0]=RCD.Recorder(HOME,cfg=conf,log=log,cex_public=_CS())
        if conf.get('record',True): log('recording: Bitstamp'+(', Binance' if conf.get('record_binance',True) else '')+(', CEX.IO' if conf.get('record_cex',True) else '')+(', liquidations' if conf.get('record_liq',True) else '')+f" to data/record (budget {conf.get('record_budget_gb',20)} GB)")
    except Exception as e_: REC[0]=None; log('recorder failed to start',type(e_).__name__,e_)
    try:
        X7['fc']=FCX.Forecasts(HOME,log=log); X7['lab']=LBX.Lab(HOME,log=log,notify=tg,cfg=dict(conf.get('lab') or {},safety=RSF('lab'))); X7["sw"]=SWLV.Swings(HOME,log=log,rec=REC[0],forecasts=X7['fc'],extra=sw_context)
    except Exception as e_: log('lab failed to start',traceback.format_exc()[-400:])
    SUP.keep('websocket',ws_thread)
    if (conf.get('news') or {}).get('on',True): SUP.keep('news',news_loop)      # V0.03
    if os.path.exists(RUN): run=json.load(open(RUN,encoding='utf-8'))
    else:
        now=pd.Timestamp.now(tz='UTC'); run={'start':(now.floor('D')-pd.Timedelta(days=1)).strftime('%Y-%m-%d'),'first_launch':str(now)}; wjson(RUN,run)
    if 'v3_start' not in run:
        now=pd.Timestamp.now(tz='UTC'); run['v3_start']=(now.floor('D')-pd.Timedelta(days=1)).strftime('%Y-%m-%d'); run['carry_start']=str(now); wjson(RUN,run)
    if 'v4_start' not in run:
        now=pd.Timestamp.now(tz='UTC'); run['v4_start']=(now.floor('D')-pd.Timedelta(days=1)).strftime('%Y-%m-%d'); wjson(RUN,run)
    if 'v7_start' not in run:
        now=pd.Timestamp.now(tz='UTC'); run['v7_start']=(now.floor('D')-pd.Timedelta(days=1)).strftime('%Y-%m-%d'); wjson(RUN,run)
    if 'v6_start' not in run:
        now=pd.Timestamp.now(tz='UTC'); run['v6_start']=(now.floor('D')-pd.Timedelta(days=1)).strftime('%Y-%m-%d'); wjson(RUN,run)
    if 'v5_start' not in run:
        now=pd.Timestamp.now(tz='UTC'); run['v5_start']=(now.floor('D')-pd.Timedelta(days=1)).strftime('%Y-%m-%d'); wjson(RUN,run)
    threading.Thread(target=init_aware,args=(m0,),daemon=True).start(); SUP.keep('aware',aware_loop)
    b5_apply(); C[0]=Collector(HOME,run); C[0].start()
    try: TWL.attach(); SUP.keep('twins',TWL.run,want=lambda: not TWL.stop)          # V0.11 stage 2 (S2E): before the first step, so its books are the twin's start
    except Exception: log('twins',traceback.format_exc()[-300:])
    for n_,b_ in list(ACCTS.items()): SUP.keep('live_'+n_,b_.run,want=lambda b_=b_: not b_.stop and ACCTS.get(b_.name) is b_)
    # V0.11 stage 2 (S2A, M3 / D9.2): a restarted account thread counts against that account's restart budget, and the budget's hang check
    # runs here, outside the accounts' own loops (a record while enforce.states is a record)
    SUP.on_restart=lambda n_: (ACCTS.get(n_[5:]).restart_note('executor','thread_restart') if str(n_).startswith('live_') and ACCTS.get(n_[5:]) is not None else None)      # S2A fix round: the executor's own loop (a name of its own had no completed step to follow it: the hang check escalated a healthy account)
    SUP.watchers.append(lambda: [b_.states_watch() for b_ in list(ACCTS.values())])
    for n_,b_ in list(MARG.items()): SUP.keep('margin_'+n_,b_.run,want=lambda b_=b_: not b_.stop and MARG.get(b_.name) is b_)
    X7['accounts_started']=True
    v_=VF.load(HOME)
    if conf.get('verify_on_start',True) and (v_ is None or v_.get('version')!=PKG): threading.Timer(90.,verify_job).start()     # once per version, after the streams settle
    threading.Timer(float(cfgv('continuity','basepoint_after_s',600)),basepoint_job).start()     # V0.03: the baseline point, once per version, after the loop and the accounts are up
    pr=None;prevl=None;need=False; load_learned(); oc_restore(); ledp_=[None]
    brain_restore()
    if os.path.exists(LED): prevl=pd.read_csv(LED,parse_dates=['time'])
    prevN=len(prevl) if prevl is not None else 0; baseline=None; bf=f'{HOME}/state/baseline.json'; lastb=None
    if os.path.exists(bf): baseline=json.load(open(bf,encoding='utf-8'))
    prev3=pd.read_csv(LED3,parse_dates=['time']) if os.path.exists(LED3) else None; N3=len(prev3) if prev3 is not None else 0; base3=json.load(open(BF3,encoding='utf-8')) if os.path.exists(BF3) else None
    prev4=pd.read_csv(LED4,parse_dates=['time']) if os.path.exists(LED4) else None; N4=len(prev4) if prev4 is not None else 0; base4=json.load(open(BF4,encoding='utf-8')) if os.path.exists(BF4) else None; rv_h=None; bid_prev=0
    prev5=pd.read_csv(LED5,parse_dates=['time']) if os.path.exists(LED5) else None; N5=len(prev5) if prev5 is not None else 0; base5=json.load(open(BF5,encoding='utf-8')) if os.path.exists(BF5) else None; plan_day=None; alerted=None; new_d=False
    prev7=pd.read_csv(LED7,parse_dates=['time']) if os.path.exists(LED7) else None; N7=len(prev7) if prev7 is not None else 0; base7=json.load(open(BF7,encoding='utf-8')) if os.path.exists(BF7) else None
    prev6=pd.read_csv(LED6,parse_dates=['time']) if os.path.exists(LED6) else None; N6=len(prev6) if prev6 is not None else 0; base6=json.load(open(BF6,encoding='utf-8')) if os.path.exists(BF6) else None
    if ES('integrity_truthful'):      # V0.11 stage 1 (FB-2): a ledger that is not this account's record (merged, restored, edited) starts a new comparison, with its reason
        prevl=ledger_prev('D',LED,prevl,run.get('start')); prev3=ledger_prev('V3',LED3,prev3,run.get('v3_start')); prev4=ledger_prev('V4',LED4,prev4,run.get('v4_start'))
        prev5=ledger_prev('V5',LED5,prev5,run.get('v5_start')); prev6=ledger_prev('V6',LED6,prev6,run.get('v6_start')); prev7=ledger_prev('V7',LED7,prev7,run.get('v7_start'))
    if os.path.exists(LABF):
        try: set_(lab=json.load(open(LABF,encoding='utf-8')))
        except Exception: pass
    try: set_(eth=json.load(open(f'{HOME}/state/eth.json',encoding='utf-8')) if os.path.exists(f'{HOME}/state/eth.json') else None)
    except Exception: pass
    try: set_(predictions=PLG.summary(HOME))
    except Exception: pass
    try: set_(research=json.load(open(f'{HOME}/app/research.json',encoding='utf-8')),fee_info=dict(exchange=EXCH,**W6.EXCHANGES[EXCH],monthly=MONTHLY,mode=PAPER_FEE_MODE,model=PFM,config_exchange=EXCH_CFG,compare_binance=W6.EXCHANGES['binance']))
    except Exception: pass
    lab_d=[None]; rec_d=[None]; SW_=[None]
    set_(phase='ממתין לנר 5 דקות')
    threading.Thread(target=loop_tick,daemon=True,name='loop_tick').start()       # 9.9.1: the loop every minute and on every fill
    while True:
        try:
            # a 5-minute bar labelled L holds the one-minute bars stamped up to and including L, so it is complete at L+60s
            now=clock_now(); bar=int(now-60)-int(now-60)%300
            if lastb==bar or now-bar-60<20: time.sleep(1); continue
            lastb=bar; until=bar+60; SF.clear(); cycle_start(bar); money_done=False; HLT.money_begin()      # V0.11 F3 (FB-13): research waits at its checkpoints
            # authoritative minute candles replace live-built ones after they close
            try:
                rows=[r for r in rest_ohlc(start=bar-1200,limit=60) if r[0]<until]; put(rows); q=None
            except Exception as e: q=f'נר רשמי לא התקבל ({type(e).__name__}); משתמש בנרות מהזרם החי'
            set_(quality=q); tk('rest')
            try: persist()
            except Exception: stage_fail('persist',traceback.format_exc())         # 9.9.2: e.g. the file is open in another program; decisions go on
            tk('persist'); m=merged(m0,until); tk('merged')
            today=(pd.Timestamp(bar,unit='s',tz='UTC')-pd.Timedelta(seconds=1)).strftime('%Y-%m-%d')
            try: oc_expire()                               # 9.9.5: the time limit of an on-chain expectation, once per bar, before any account compares
            except Exception: pass
            dcut_=None; dq_look(m,bar)                    # V0.11 S2D (X1): the data is looked at before the day's preparation reads it
            if pr is None or pr['day']!=today or OCK.get('reprep'):
                if OCK.get('reprep'): OCK['reprep']=False; log('prep again: the on-chain source changed')
                set_(phase='מכין את החלטות היום'); log('daily prep'); pr0_=pr; pr=prep(m,run['start']); log('prep ok'); need=True; tk('prep')
                if pr0_ is not None and pr0_.get('day')==pr['day'] and 'mtf' in pr0_: pr['mtf']=pr0_['mtf']      # 9.9.5: a same-day reprep keeps the day's direction model
                if (pr0_ is None or pr0_.get('day')!=pr['day']) and ES('d_newday_bar') and prevl is not None and len(prevl):
                    # 9.9.5: a 00:00 bar is always decided with the previous day's prep: its harvest gate came from that prep's last, partial row
                    # (the close at 00:05, and the on-chain of the day before, not in yet). A prep of a new day makes that row again with the full
                    # day, so when D's last booked rows are at a 00:00 bar after the previous prep's day (not yet made again by a later prep) they
                    # are left out of D's comparison in this bar (with live on-chain data on, the gate of that bar can change most days). Also after
                    # a restart (the previous prep's day from its record) or a gap over several days. An older 00:00 bar is compared as before.
                    # A row added there is not a change anyway (the comparison covers the rows already booked).
                    try:
                        pd0_=(pr0_ or {}).get('day')
                        if pd0_ is None:
                            # after a restart: the day of the prep that booked D's ledger (written right after the ledger; the on-chain record's
                            # day is written earlier in the bar, so a stop in between would name the new day for rows the old prep booked)
                            try: pd0_=(json.load(open(LEDP,encoding='utf-8')) or {}).get('day')
                            except Exception: pd0_=None
                        t_=pd.to_datetime(prevl.time,utc=True).max()
                        if pd0_ and t_==t_.normalize() and t_>pd.Timestamp(pd0_,tz='UTC'): dcut_=t_
                    except Exception: dcut_=None
                try: oc_note_change(pr)                    # 9.9.5: an on-chain change on purpose turns the next integrity alarms into one note
                except Exception: log('on-chain change note',traceback.format_exc()[-300:])
                if (pr.get('onchain') or {}).get('need_check') and not OCK['busy']: JOBS.thread('onchain_check',onchain_check_job,pr['d'],wait=3600,tries=0)
                c5_daily()
                try: b5_new_day(pr,m)                      # V0.11 S2D (D10.5, D11.2): a record, in a thread of its own
                except Exception: log('b5 daily',traceback.format_exc()[-300:])
            # 9.9.2 (audit, stage 0.3): the real-money path first, in its own block, before the paper accounts. In 9.9.1 everything ran in one
            # try in the order D, V3, V4 ... V7, live_plan, so an error in any paper account skipped the plan for real money, and decision_time
            # (set after V3) hid that from the stall guard. decision_time is now set only once the plan for real money was made.
            px=float(m.close.iloc[-1]); I_=light_I(m,pr); tk('light_I'); F_=forecast_1d(I_['b5']); tk('forecast')      # V0.11 F3 (FB-12): kept within a day
            # 9.9.3 (stage 1.6, 2.1, D1 hook): every plan carries the decision cycle id, the data-quality record and the downside-surprise flag
            # 9.9.3 batch C5: the surprise monitor (PIT of the last 1h/4h/1d moves), the market state and the Risk Authority, before the plans.
            # V0.11 (S0-13): these lines live in bar_safety (a part that fails no longer leaves its field out of the plan: engine_safety.failclosed_parts)
            dq_,sp_,stx_,rk_,bparts_=bar_safety(m,q,bar,pr,px)
            extra_=dict(cycle_id=CYC['id'],dq=dq_,surprise=sp_,**({'state':stx_} if stx_ else {}),**x28_extra())      # 9.9.24: lessons, stamp, realizable (read from memory)
            extra_['parts']=plan_parts(bparts_); CYC['parts']=extra_['parts']      # V0.11 (S0-13, S0-15): which part of the plan was made, failed or is off
            extra_.update(ref_extra(I_))               # V0.06: ref (other venues' mids) and usd_ils, for the orders' record (livebot._life); V0.11 S2B: + the sentinel's vol      # 9.9.24: lessons, stamp, realizable (read from memory)
            c=core=lots=0.; Vd_=None; ch=None; tv=None; act=[]; closed=openl=None; led=pd.DataFrame(); t3=None; V3=V4v=V5v=V6v=V7v=None; car=None; ch3=ch4=ch5=ch6=None     # V0.11 stage 1 (FB-2): ICMP (the comparisons not yet alarmed) is emptied by integrity_alarms, not here
            money_ok=money_plans(m,pr,I_,F_,px,bar,extra_,rk_)      # V0.11 (S0-16): the money block, moved unchanged (and a twin that did not load is a failure)
            tk('live_plan'); money_done=True; money_path_done(bar,money_ok)
            try: short_twins_run()                     # V0.11 F3 (FB-12): the hourly paper short twins, after the plans were delivered
            except Exception: log('short twins',traceback.format_exc()[-300:])
            try: tradeplan_now(True)                   # 9.9.17: the step plan of this bar, counted (paper)
            except Exception: pass
            try: xp_real_fills()                       # V0.03: every real fill also goes to the experience store (9.0.5)
            except Exception: log('experience fills',traceback.format_exc()[-300:])
            if money_ok: set_(decision_time=dt.datetime.now(dt.timezone.utc).isoformat()[:19],phase='פעיל')
            paper_prep(pr)                             # V0.11 (B6 fix round): a new preparation drops the paper accounts' last runs (engine_safety.pace_skip_prep)
            pday_=PPR['n'] if ES('paper_daily') else None
            paper_now=pace_due('paper',bar,day=pday_) if pday_ is not None else True
            try:     # 9.9.2: each paper account in its own block, so one failure cannot stop the others
                if not paper_now and 'd' in PXD: raise PaceSkip()
                led,closed,openl=decide(m,pr)
                if (S.get('error') or '').startswith('החלטות קודמות'): set_(error=None)   # 7.0: the message shows the current state, not an old one
                ch=None
                if prevl is not None and len(prevl):
                    p_=prevl.sort_values(['time','track','side','price','btc'],kind='mergesort').reset_index(drop=True); n=led
                    if dcut_ is not None:
                        try: p_=p_[pd.to_datetime(p_.time,utc=True)<dcut_].reset_index(drop=True); n=led[pd.to_datetime(led.time,utc=True)<dcut_]
                        except Exception: n=led
                    ch=ledger_changed('D',p_,n)          # V0.11 stage 1 (FB-2): off = stage 0's expression (ledgercheck.legacy)
                newr=led.iloc[prevN:]; tmp=LED+'.tmp'; led.to_csv(tmp,index=False); os.replace(tmp,LED); prevl=led; prevN=len(led); ledger_stamp(LED,run.get('start'),len(led))
                if ledp_[0]!=pr['day']:
                    try: wjson(LEDP,dict(day=pr['day'])); ledp_[0]=pr['day']        # 9.9.5: the prep day this ledger was booked with (D's cut after a restart)
                    except Exception: pass
                c,core,lots=book(led); px=float(m.close.iloc[-1]); Vd_=c+(core+lots)*px
                if baseline is None:
                    baseline={'time':str(m.index[-1]),'price':px,'value':Vd_}; wjson(bf,baseline)
                tgt=pr['E'].dropna(); tv=float(tgt.iloc[-1]*100) if len(tgt) else None
                act=[{'t':str(x.time)[:16],'track':HE[x.track],'side':HE[x.side],'price':round(x.price,2),'usd':round(x.usd,2)} for x in led.tail(30).itertuples()][::-1]
                PXD['d']=dict(c=c,core=core,lots=lots,tv=tv,act=act,closed=closed,openl=openl,ch=ch,n=len(led))
                pd.DataFrame([{'t':str(m.index[-1]),'value':Vd_,'hold':baseline['value']*px/baseline['price'],'px':px}]).to_csv(LOG,mode='a',header=not os.path.exists(LOG),index=False)
            except PaceSkip:
                x_=PXD['d']; c,core,lots,tv,act,closed,openl,ch=(x_[k_] for k_ in ('c','core','lots','tv','act','closed','openl','ch')); Vd_=c+(core+lots)*px
                try: pd.DataFrame([{'t':str(m.index[-1]),'value':Vd_,'hold':baseline['value']*px/baseline['price'],'px':px}]).to_csv(LOG,mode='a',header=not os.path.exists(LOG),index=False)
                except Exception: pass
            except Exception: stage_fail('D',traceback.format_exc())
            tk('D')
            try:     # 9.9.2: each paper account in its own block, so one failure cannot stop the others
                # V3 core: the main account
                if not paper_now and 'v3' in PXD: raise PaceSkip()
                r3=decide_v3(m,pr,run['v3_start'],I_); L3=r3['L']; ch3=None
                if prev3 is not None and len(prev3): ch3=ledger_changed('V3',prev3,L3)
                new3=L3.iloc[N3:]; tmp=LED3+'.tmp'; L3.to_csv(tmp,index=False); os.replace(tmp,LED3); prev3=L3; N3=len(L3); ledger_stamp(LED3,run.get('v3_start'),len(L3))
                c3=float(r3['cash'].sum()); b3=float(r3['btc'].sum()); V3=c3+b3*px
                if base3 is None:
                    base3={'time':str(m.index[-1]),'price':px,'value':V3}; wjson(BF3,base3)
                e3=r3['E'].dropna(); t3=float(e3.iloc[-1]*100) if len(e3) else None; A.set_target(t3)
                act3=[{'t':str(x.time)[:16],'side':HE[x.side],'price':round(x.price,2),'usd':round(x.usd,2)} for x in L3.tail(30).itertuples()][::-1]
                car=None
                try: car=C[0].live['carry']['paper']['value']
                except Exception: pass
                set_(data_until=str(m.index[-1])[:16],closed=closed,open_lots=openl,phase='פעיל',
                     d=dict(cash=c,btc=core+lots,actions=act,target=tv,integrity=ch,baseline=baseline,n=len(led)),v3=dict(cash=c3,btc=b3,actions=act3,target=t3,integrity=ch3,baseline=base3,n=len(L3)))
                pd.DataFrame([{'t':str(m.index[-1]),'v3':V3,'d':Vd_,'hold':base3['value']*px/base3['price'],'carry':car,'px':px}]).to_csv(LOG3,mode='a',header=not os.path.exists(LOG3),index=False)
                PXD['v3']=dict(c3=c3,b3=b3,t3=t3,act3=act3,ch3=ch3,n=len(L3))
            except PaceSkip:
                # V0.06: the hours between the daily runs: the same holdings marked to the price; the data time and the phase still move every bar
                x_=PXD['v3']; c3,b3,t3,act3,ch3=(x_[k_] for k_ in ('c3','b3','t3','act3','ch3')); V3=c3+b3*px
                car=None
                try: car=C[0].live['carry']['paper']['value']
                except Exception: pass
                set_(data_until=str(m.index[-1])[:16],closed=closed,open_lots=openl,phase='פעיל',
                     d=dict(cash=c,btc=core+lots,actions=act,target=tv,integrity=ch,baseline=baseline,n=(PXD.get('d') or {}).get('n')),v3=dict(cash=c3,btc=b3,actions=act3,target=t3,integrity=ch3,baseline=base3,n=x_['n'],daily=True))
                try: pd.DataFrame([{'t':str(m.index[-1]),'v3':V3,'d':Vd_,'hold':base3['value']*px/base3['price'],'carry':car,'px':px}]).to_csv(LOG3,mode='a',header=not os.path.exists(LOG3),index=False)
                except Exception: pass
            except Exception: stage_fail('V3',traceback.format_exc())
            tk('V3')
            try:     # 9.9.2: each paper account in its own block, so one failure cannot stop the others
                # V4: the main account = the same core plus the range bid on idle cash
                if not paper_now and 'v4' in PXD: raise PaceSkip()
                r4=decide_v4(m,pr,run['v4_start'],I_,F_); L4=r4['L']; ch4=None
                if prev4 is not None and len(prev4): ch4=ledger_changed('V4',prev4,L4)
                new4=L4.iloc[N4:]; tmp=LED4+'.tmp'; L4.to_csv(tmp,index=False); os.replace(tmp,LED4); prev4=L4; N4=len(L4); ledger_stamp(LED4,run.get('v4_start'),len(L4))
                c4=r4['cash']; b4=r4['btc']+r4['bid_btc']; V4v=c4+b4*px
                if base4 is None:
                    base4={'time':str(m.index[-1]),'price':px,'value':V4v}; wjson(BF4,base4)
                act4=[{'t':str(x.time)[:16],'track':HE[x.track],'side':HE[x.side],'price':round(x.price,2),'usd':round(x.usd,2)} for x in L4.tail(30).itertuples()][::-1]
                o4=r4['order']; set_(v4=dict(cash=c4,btc=b4,actions=act4,target=t3,integrity=ch4,baseline=base4,n=len(L4),order=o4,trips=len(r4['RT'])))
                PXD['v4']=dict(c4=c4,b4=b4)
            except PaceSkip: c4,b4=PXD['v4']['c4'],PXD['v4']['b4']; V4v=c4+b4*px
            except Exception: stage_fail('V4',traceback.format_exc())
            tk('V4'); Fb=F_ if ES('f_fresh') else r4['F']        # 9.9.3 (audit Z13/A1): V5-V7 and the jobs after the bar read this bar's forecast even when V4 failed
            try:     # 9.9.2: each paper account in its own block, so one failure cannot stop the others
                # V5: the main account = the same core plus a bid that picks its own settings from its own closed trips
                # 9.9.19: V5 and V6 are earlier versions of V7 (the diversity measure: copies of each other). On a slow computer they are
                # recomputed every 15 minutes or once an hour, and marked to the price in between; on a fast one, every bar. V7 needs V5's
                # trips of the day, so the first bar of every day always runs them.
                old_now=pace_due('old',bar) or 'v5_trips' not in pr if pday_ is None else (pace_due('old',bar,day=pday_) or 'v5_trips' not in pr)      # V0.06: once per preparation (paper_daily)
                # V0.11 (S0-18, engine_safety.pace_skip_pxd): skip only after a run of this process succeeded (as V4); V0.10 skipped on the pace alone,
                # and the handler read c5/b5_ that exist only after a success, so a V5 that failed on the first bar of a prep raised NameError on the
                # next bar out of this block (V6, paper V7, CUR, the history and the daily jobs were skipped until the next prep)
                if not old_now and ('v5' in PXD or not ES('pace_skip_pxd',True)): raise PaceSkip()
                r5=decide_v5(m,pr,run['v5_start'],I_,Fb); L5=r5['L']; ch5=None
                if prev5 is not None and len(prev5): ch5=ledger_changed('V5',prev5,L5)
                new5=L5.iloc[N5:]; tmp=LED5+'.tmp'; L5.to_csv(tmp,index=False); os.replace(tmp,LED5); prev5=L5; N5=len(L5); ledger_stamp(LED5,run.get('v5_start'),len(L5))
                c5=r5['cash']; b5_=r5['btc']+r5['bid_btc']; V5v=c5+b5_*px
                if base5 is None:
                    base5={'time':str(m.index[-1]),'price':px,'value':V5v}; wjson(BF5,base5)
                act5=[{'t':str(x.time)[:16],'track':HE[x.track],'side':HE[x.side],'price':round(x.price,2),'usd':round(x.usd,2)} for x in L5.tail(30).itertuples()][::-1]
                o5=r5['order']; set_(v5=dict(cash=c5,btc=b5_,actions=act5,target=t3,integrity=ch5,baseline=base5,n=len(L5),order=o5,trips=len(r5['RT'])),choices=r5['choices'][-8:])
                PXD['v5']=dict(c5=c5,b5=b5_)
            except PaceSkip: V5v=PXD['v5']['c5']+PXD['v5']['b5']*px if ES('pace_skip_pxd',True) and 'v5' in PXD else c5+b5_*px
            except Exception: stage_fail('V5',traceback.format_exc())
            tk('V5')
            try:     # 9.9.2: each paper account in its own block, so one failure cannot stop the others
                # V6: the main account = V5 decisions, interest on idle cash, fees of the exchange set in config.json
                if not old_now and ('v6' in PXD or not ES('pace_skip_pxd',True)): raise PaceSkip()      # V0.11 (S0-18): as V5
                r6=decide_v6(m,pr,run['v6_start'],I_,Fb); L6=r6['L']; ch6=None
                if prev6 is not None and len(prev6): ch6=ledger_changed('V6',prev6,L6,'rel')      # interest revisions move amounts by cents
                new6=L6.iloc[N6:]; tmp=LED6+'.tmp'; L6.to_csv(tmp,index=False); os.replace(tmp,LED6); prev6=L6; N6=len(L6); ledger_stamp(LED6,run.get('v6_start'),len(L6))
                c6=r6['cash']; b6_=r6['btc']+r6['bid_btc']; V6v=c6+b6_*px
                if base6 is None:
                    base6={'time':str(m.index[-1]),'price':px,'value':V6v}; wjson(BF6,base6)
                act6=[{'t':str(x.time)[:16],'track':HE[x.track],'side':HE[x.side],'price':round(x.price,2),'usd':round(x.usd,2)} for x in L6.tail(30).itertuples()][::-1]
                o6=r6['order']; set_(v6=dict(cash=c6,btc=b6_,actions=act6,target=t3,integrity=ch6,baseline=base6,n=len(L6),order=o6,trips=len(r6['RT']),interest=r6['interest']),choices=r6['choices'][-8:])
                PXD['v6']=dict(c6=c6,b6=b6_)
                if MONTHLY>0:
                    try:
                        rd=decide_v6(m,pr,run['v6_start'],I_,Fb,MONTHLY); vd_=float(rd['eq'].iloc[-1]); end_=pd.Timestamp(bar,unit='s',tz='UTC'); pxs=rd['cash']+(rd['btc']+rd['bid_btc'])*px; set_(v6d=dict(value=pxs,deposited=rd['deposited'],irr=W6.irr(rd['flows'],pxs,end_),monthly=MONTHLY))
                    except Exception: log('deposits',traceback.format_exc()[-300:])
            except PaceSkip: V6v=PXD['v6']['c6']+PXD['v6']['b6']*px if ES('pace_skip_pxd',True) and 'v6' in PXD else c6+b6_*px
            except Exception: stage_fail('V6',traceback.format_exc())
            tk('V6')
            try:     # 9.9.2: each paper account in its own block, so one failure cannot stop the others
                # V7: the main account = V6 plus the short sleeve; every order and daily decision is logged by the frozen code itself
                r7=decide_v7(m,pr,run['v7_start'],I_,Fb); L7=r7['L']; ch7=None
                if prev7 is not None and len(prev7): ch7=ledger_changed('V7',prev7,L7,'rel',track=True)
                new7=L7.iloc[N7:]; tmp=LED7+'.tmp'; L7.to_csv(tmp,index=False); os.replace(tmp,LED7); prev7=L7; N7=len(L7); ledger_stamp(LED7,run.get('v7_start'),len(L7))
                V7v=W7.value_now(r7,px); c7=r7['cash']; b7_=r7['btc']+r7['bid_btc']
                if base7 is None:
                    base7={'time':str(m.index[-1]),'price':px,'value':V7v}; wjson(BF7,base7)
                HE7={**HE,'SHORT':'שורט'}
                act7=[{'t':str(x.time)[:16],'track':HE7[x.track],'side':HE7[x.side],'price':round(x.price,2),'usd':round(x.usd,2)} for x in L7.tail(30).itertuples()][::-1]
                o7=r7['order']; O7=r7['orders']; D7=r7['days']
                lo_=[dict(placed=str(x.placed)[:16],level=round(float(x.level),2),usd=round(float(x.usd),2),outcome=W7.OUTCOME.get(int(x.outcome),'פתוחה'),end=None if pd.isna(x.end) else str(x.end)[:16]) for x in O7.tail(500).itertuples()][::-1]
                ld_=[dict(date=str(i_.date()),target=None if x.target!=x.target else round(x.target*100),wanted=round(float(x.wanted),2),done=round(float(x.done),2),reason=W7.REASON.get(int(x.reason),''),interest=round(float(x.interest),4),funding=round(float(x.funding),4)) for i_,x in D7.tail(500).iterrows()][::-1]
                set_(v7=dict(cash=c7,btc=b7_,short_btc=r7['short_btc'],short_entry=r7['short_entry'],actions=act7,target=t3,integrity=ch7,baseline=base7,n=len(L7),order=o7,trips=len(r7['RT']),interest=r7['interest'],funding=r7['funding_total']),live_orders=lo_,live_days=ld_,choices=r7['choices'][-8:])
            except Exception: stage_fail('V7',traceback.format_exc())
            tk('V7')
            if not ES('fail_counts_end'): fail_counts_reset()                                # 9.9.2: reset here (before the rest of the bar ran)
            if not SF and (S.get('error') or '').startswith(('חלק מהנר נכשל','התוכנית לכסף האמיתי לא נבנתה')): set_(error=None)
            if 'V7' in SF: raise RuntimeError('V7 failed this bar: '+SF['V7'].strip().splitlines()[-1][:200])     # what follows reads V7's result
            CUR.update(m=m,pr=pr,I=I_,F=F_,day=pr['day'],r7=r7)
            try:                                       # 9.9.6: the scenario engine (its own thread; it can never stop or slow this loop)
                if SCN is not None and not FRZ('scen_bar'): SCN.on_bar(m,scen_signals(r7))
            except Exception: log('scenario engine',traceback.format_exc()[-300:])
            if conf.get('lab_on',True): JOBS.thread('lab_step',lab_step,m,tries=0,exclusive=False)
            ctrl_now=pace_due('ctrl',bar) if pday_ is None else pace_due('ctrl',bar,day=pday_)                  # 9.9.17: on a slow computer the control accounts (three more full V7 runs) and the V8 candidate run once an hour, not every bar
            try:
                cv={}; ex_c=oc_expected('ctrl')
                for k_,(nm_,kw_) in (CTRL.items() if ctrl_now else ()):
                    a_=ctrl_step(k_,decide_v7(m,pr,run['v7_start'],I_,Fb,**kw_),px,str(m.index[-1]),run); a_['t3']=t3; cv[k_]=a_
                    if a_['integrity'] not in (None,0) and not ex_c: set_(error=f'החלטות קודמות של חשבון הביקורת {k_} השתנו')
                if ex_c and ctrl_now: oc_consume('ctrl')
                set_(**cv)
                a_=cv.get('v7n') or (S.get('v7n') if (not ctrl_now and ES('paper_daily')) else None)      # V0.06: marked to the price between the daily runs
                if a_: pd.DataFrame([{'t':str(m.index[-1]),'v7n':W7.value_now({'cash':a_['cash'],'btc':a_['btc'],'bid_btc':0.,'short_btc':a_['short_btc'],'short_entry':a_['short_entry']},px),'v7':V7v,'px':px}]).to_csv(LOGN,mode='a',header=not os.path.exists(LOGN),index=False)
                a_=cv.get('v7ns') or (S.get('v7ns') if (not ctrl_now and ES('paper_daily')) else None)      # V0.06: marked to the price between the daily runs                          # V0.06: the spot benchmark of the real account (no interest, no short)
                if a_: pd.DataFrame([{'t':str(m.index[-1]),'v7ns':W7.value_now({'cash':a_['cash'],'btc':a_['btc'],'bid_btc':0.,'short_btc':a_['short_btc'],'short_entry':a_['short_entry']},px),'v7':V7v,'px':px}]).to_csv(LOGNS,mode='a',header=not os.path.exists(LOGNS),index=False)
            except Exception: log('control accounts',traceback.format_exc()[-400:])
            if SIMVT is not None and ctrl_now:
                try:
                    rv_=decide_v7vt(m,pr,run['v7_start'],I_,Fb); a_=ctrl_step('v7v',rv_,px,str(m.index[-1]),run); a_['t3']=t3; a_['scale']=round(rv_['vt_scale'],3); a_['rv']=None if rv_['vt_rv'] is None else round(rv_['vt_rv']*100,1); set_(v7v=a_)
                    if a_['integrity'] not in (None,0) and not oc_expected('v8'): set_(error='החלטות קודמות של חשבון V8 המועמד השתנו')
                    oc_consume('v8')
                    vv_=W7.value_now({'cash':a_['cash'],'btc':a_['btc'],'bid_btc':0.,'short_btc':a_['short_btc'],'short_entry':a_['short_entry']},px)
                    pd.DataFrame([{'t':str(m.index[-1]),'v7v':vv_,'v7':V7v,'hold':base7['value']*px/base7['price'],'px':px}]).to_csv(LOGV,mode='a',header=not os.path.exists(LOGV),index=False)
                except Exception: log('v8 candidate',traceback.format_exc()[-400:])
            try: rc99_loop(m)                                                   # 9.9: the event loop, every minute (cheap: no file read unless the journal changed)
            except Exception: log('9.9 loop',traceback.format_exc()[-300:])
            band_pid_due(m)                                                    # V0.11 stage 2 (S2F): the weight-0 band, once an hour, in the background
            h1_=m.index[-1].floor('1h')
            if BHX.get('t')!=h1_:
                BHX['t']=h1_; threading.Thread(target=arena_job,name='arena',daemon=True).start(); threading.Thread(target=multi_job,name='multi',daemon=True).start(); threading.Thread(target=replay_job,name='replay',daemon=True).start(); threading.Thread(target=super_job,name='super',daemon=True).start(); JOBS.thread('brain_shadow',brain_shadow_job,m,tries=0,exclusive=False); JOBS.thread('rc99_hourly',rc99_hourly,m,tries=0,exclusive=False)
                if cfgv('analog','on',True) and not FRZ('analog') and time.time()-STARTED>float(cfgv('analog','start_delay_s',900)): JOBS.thread('analog',analog_job,m,tries=0)     # 9.9.3 batch C5 (proposal G), context only
            b4_=m.index[-1].floor('4h')
            if SW_[0]!=b4_: SW_[0]=b4_; JOBS.thread('swing',swing_job,I_,px,wait=600,tries=2)      # 9.9.8: waits for the slot (on a one-slot PC it lost the slot to 'analog' every time and never ran)
            if o7['state']==1 and bid_prev!=1: A.ev('bid_on',f"תנודתיות צפויה גבוהה (פי {o7['vol_ratio']}). פקודת קנייה על נייר ב-{o7['level']:,.0f}$",True,3600)
            bid_prev=o7['state']
            hr=bar-bar%3600
            if hr!=rv_h:
                rv_h=hr; FF={'1d':Fb}; rv={'1d':W4.range_view(Fb,'1d')}; tail=I_['b5'].iloc[-5*365*288:]
                for rule in ('1h','4h'): FF[rule]=W4.forecast(tail,rule); rv[rule]=W4.range_view(FF[rule],rule)
                for rule in rv:
                    # self-corrected levels (adaptive conformal): shown and graded next to the frozen ones, never traded
                    try:
                        if rv[rule]: rv[rule]['aci']=SCR.aci_levels(FF[rule],rule)
                    except Exception: log('aci',traceback.format_exc()[-300:])
                try:
                    if CTX4H[0] and rv.get('4h'): rv['4h']['aci_ctx']=SCR.ctx_apply(CTX4H[0],rv['4h']['start'],rv['4h']['ref'],rv['4h']['expected_range_pct'])
                except Exception: log('context apply',traceback.format_exc()[-300:])
                set_(ranges=rv)
                try: PLG.add(HOME,PLG.range_rows(rv))
                except Exception: log('predictions',traceback.format_exc()[-300:])
            # plan and self-review: written from what the bots produced, never fed back into trades
            try:
                if plan_day!=pr['day'] or 'cons' not in pr:
                    # 9.9.5: a same-day reprep (an on-chain source switch) builds a new pr without the planner fields: they are made again from it,
                    # without the daily jobs (9.9.4 raised KeyError 'cons' on every bar until the next day)
                    new_d=new_d or plan_day!=pr['day']; plan_day=pr['day']; pr['E_x']=PL.experts(pr['px'],pr['d'],pr['E0'],pr['ml'],pr['rule'],pr['q'],f'{HOME}/learn'); pr['cons']=PL.consensus(pr['E_x']); pr['pend']=PL.pending_change(pr['E0'],t3)
                if new_d:
                    new_d=False; j=PL.update_journal(JRN,Fb,pr['E_x'],pr['d'].close,L7,None); rv_=PL.review(j); set_(scoreboard=PL.scoreboard(pr['E_x'],pr['d'].close),self_review=rv_)
                    if rv_ and rv_.get('alert') and alerted!=pr['day']: alerted=pr['day']; tg('בדיקה עצמית: '+' '.join(rv_['notes']))
                    JOBS.thread('expect',daily_expect,m,pr,I_,Fb,r7['days'],wait=1800)
                    JOBS.thread('brain',brain_job,m,pr,I_,Fb,wait=1800)
                    JOBS.thread('loop',loop_job,pr,r7,px,wait=1800); JOBS.thread('markouts',markouts_job,wait=1800,tries=0); JOBS.thread('venue_agg',venue_agg_job,wait=1800,tries=0); JOBS.thread('obmodel',OBM.run,HOME,harvest_fee()*100,wait=1800,tries=0)
                    if conf.get('reconcile',True) and rec_d[0]!=pr['day']: rec_d[0]=pr['day']; JOBS.thread('reconcile',daily_reconcile,run['v7_start'],wait=3600)
                with L: s_=dict(forecast=S.get('forecast'),skill=S.get('skill'),ranges=S.get('ranges'),review=S.get('review'),a=acct(S.get('v7'),px))
                set_(plan=PL.make_plan(px,s_['a'],s_['ranges'],pr['cons'],pr['pend'],s_['forecast'],s_['skill'],o7),corrections=PL.corrections(r7['choices'],s_['review'],A.state,Fb))
            except Exception: log('planner',traceback.format_exc()[-500:])
            # multi-timeframe direction model: trained once a day, read every bar, graded live; forecast only
            try:
                core_=pd.Series(V.confirm(I_['E0'],5).values,index=I_['dt']).reindex(I_['b5'].index,method='ffill').values
                if 'mtf' not in pr: pr['mtf']=MT.train(I_['b5'],core_); log('direction model trained',{h:m['test'] for h,m in pr['mtf'].items()})
                mp=MT.predict(pr['mtf'],I_['b5'],core_); lv=MT.log_and_score(f'{HOME}/state/mtf_log.csv',I_['b5'],mp)
                for x_ in mp: x_['live']=lv.get(x_['h'])
                set_(mtf=mp)
            except Exception: log('direction model',traceback.format_exc()[-400:])
            # fill audit: the real tape against the bar rule, on the live bid and on shadow levels
            try:
                FA.on_bar(float(I_['b5'].low.iloc[-1]),time.time()); items=[]; DUR={'1h':3600,'4h':14400,'1d':86400}
                for k_,x_ in (S.get('ranges') or {}).items():
                    if not x_: continue
                    t0_=pd.Timestamp(x_['start'],tz='UTC').timestamp()-300
                    for p_ in ('30','50','70'): items.append(dict(key=f"{k_}_{x_['start']}_{p_}",kind=k_,price=x_['levels'][p_]['low'],usd=1000.,expires=t0_+DUR[k_]+300))
                if o7['state']==1: items.append(dict(key=f"bid_{o7['placed_or_filled']}",kind='bid',price=o7['level'],usd=o7['notional'],expires=(pd.Timestamp(o7['placed_or_filled']).timestamp()-300)+86400+300))
                FA.set_levels(items,time.time()); FA.save(); set_(fill_audit=FA.summary())
            except Exception: log('fills',traceback.format_exc()[-400:])
            # automatic data tests, weekly, away from the decision loop
            if lab_d[0]!=pr['day'] and (not os.path.exists(LABF) or time.time()-os.path.getmtime(LABF)>6*86400 or 'micro' not in (S.get('lab') or {})):
                lab_d[0]=pr['day']
                def lab_job(cl,Fw,bb,tr):
                    try:
                        o_=LB.run(HOME,cl,Fw,W4.features(Fw,bb,'1d'),tr)
                        try: o_['skew']=OPS.skew_test(HOME,cl)
                        except Exception as e_: o_['skew']=dict(status='שגיאה',detail=type(e_).__name__)
                        tmp_=LABF+'.tmp'; json.dump(o_,open(tmp_,'w',encoding='utf-8'),ensure_ascii=False,default=str); os.replace(tmp_,LABF); set_(lab=o_); log('lab done')
                    except Exception: log('lab',traceback.format_exc()[-400:])
                if conf.get('eth',True): JOBS.thread('eth',eth_job,wait=1800)
                g_=(r7['order'].get('setting') or {}); key_=(g_.get('touch_pct'),g_.get('hold_days'),g_.get('vol_ratio')); JOBS.thread('lab_job',lab_job,pd.Series(pr['d'].close.values,index=pr['d'].index),Fb,I_['b5'],pr['v5_trips'].get(key_),wait=3600)
            try:     # 9.9.2: the history files of the paper accounts; one that failed this bar is skipped, the rest still run
                pd.DataFrame([{'t':str(m.index[-1]),'v4':V4v,'v3':V3,'d':Vd_,'hold':base4['value']*px/base4['price'],'carry':car,'px':px}]).to_csv(LOG4,mode='a',header=not os.path.exists(LOG4),index=False)
                pd.DataFrame([{'t':str(m.index[-1]),'v7':V7v,'v6':V6v,'v3':V3,'d':Vd_,'hold':base7['value']*px/base7['price'],'px':px}]).to_csv(LOG7,mode='a',header=not os.path.exists(LOG7),index=False)
                try:
                    if S.get('v7s') and S.get('v6c'):
                        vs_=W7.value_now({'cash':S['v7s']['cash'],'btc':S['v7s']['btc'],'bid_btc':0.,'short_btc':S['v7s']['short_btc'],'short_entry':S['v7s']['short_entry']},px); vc_=S['v6c']['cash']+S['v6c']['btc']*px
                        pd.DataFrame([{'t':str(m.index[-1]),'v7':V7v,'v7s':vs_,'v6c':vc_,'hold':base7['value']*px/base7['price'],'px':px}]).to_csv(LOGC,mode='a',header=not os.path.exists(LOGC),index=False)
                except Exception: log('control log',traceback.format_exc()[-300:])
                pd.DataFrame([{'t':str(m.index[-1]),'v6':V6v,'v5':V5v,'v3':V3,'d':Vd_,'hold':base6['value']*px/base6['price'],'px':px}]).to_csv(LOG6,mode='a',header=not os.path.exists(LOG6),index=False)
                pd.DataFrame([{'t':str(m.index[-1]),'v5':V5v,'v4':V4v,'v3':V3,'d':Vd_,'hold':base5['value']*px/base5['price'],'px':px}]).to_csv(LOG5,mode='a',header=not os.path.exists(LOG5),index=False)
                log(f'bar {str(m.index[-1])[:16]} V7 {V7v:.2f} actions {len(L7)} new {len(new7)} changed {ch7} bid {o7["state"]} short {r7["short_btc"]:.5f} | V6 {V6v:.2f} actions {len(L6)} new {len(new6)} changed {ch6} bid {o6["state"]} interest {r6["interest"]:.4f} | V5 {V5v:.2f} changed {ch5} | V4 {V4v:.2f} changed {ch4} | V3 {V3:.2f} changed {ch3} | D {Vd_:.2f} changed {ch}')
            except Exception: stage_fail('history',traceback.format_exc())
            if not (oc_expected('V7') and ch7 not in (None,0)):          # 9.9.5: after an on-chain change the 'new' rows are the recomputed past, not new trades
                for x in new7.itertuples(): tg(f"V7 {HE7[x.side]} ({HE7[x.track]}): {x.usd:.2f}$ במחיר {x.price:,.2f}$")
            integrity_alarms((('V7',ch7),('V6',ch6),('V5',ch5),('V4',ch4),('V3',ch3),('D',ch)),fresh=ICMP if ES('integrity_truthful') else None)     # 9.9.5: an on-chain change on purpose: one note instead; V0.11 stage 1 (FB-2): only the comparisons not yet alarmed
            if need: need=False; JOBS.thread('learner',learner_then_combined,pr['day'],wait=3600)
            tk('after_bar')
            if ES('fail_counts_end'): fail_counts_reset()       # 9.9.3 (audit Z12): counts of bars in a row, reset once the whole bar ran
            try: cycle_end('ok' if not SF else 'partial')
            except Exception: log('decision record',traceback.format_exc()[-300:])
        except Exception as e:
            tb_=traceback.format_exc(); log('step error',tb_[-600:])
            pre_m_=bool(ES('pre_money_label') and not money_done and CYC.get('bar') is not None)
            if pre_m_:
                # 9.9.3 (audit Z12): a failure before the real-money plan was made (data, prep, inputs) is a money-path failure: 9.9.1/9.9.2
                # reported it as the paper account 'bar', at bars 3, 30 and 300 only
                stage_fail('pre_money',tb_,money=True,where=CYC.get('last_stage'))
            else: stage_fail('bar',tb_)
            if ES('fail_counts_end'): fail_counts_reset()
            try: cycle_end('failed_pre_money' if not money_done else 'failed',tb_)
            except Exception: log('decision record',traceback.format_exc()[-300:])
            # 9.9.3: the page keeps saying that the money plan was not made (the raw exception alone hid it); same prefix the next good bar clears
            set_(error=(f'התוכנית לכסף האמיתי לא נבנתה בנר הזה: כשל לפני נתיב הכסף (אחרי השלב {CYC.get("last_stage") or "תחילת הנר"}): ' if pre_m_ else '')+f'{type(e).__name__}: {e}'[:200]); time.sleep(5)
HC={'m':0,'d':[]}
def acct(a,p):
    if not a or a.get('cash') is None or not a.get('baseline') or not p: return a
    b=a['baseline']; sq=a.get('short_btc') or 0.; v=a['cash']+a['btc']*p+sq*((a.get('short_entry') or p)-p); h=b['value']*p/b['price']
    return {**a,'value':v,'hold':h,'exposure':(a['btc']-sq)*p/v*100 if v else 0,'bot_pct':v/b['value']*100-100,'hold_pct':h/b['value']*100-100,'btc_equiv':v/p,'hold_btc':b['value']/b['price']}
def brain_shadow_job(m):
    """8.2: the continuous brain in shadow, once an hour, on hourly bars kept in memory (built once from the minute history, then extended)."""
    agg={'open':'first','high':'max','low':'min','close':'last','volume':'sum'}; h=BHX.get('h')
    tail=m[m.index>=m.index[-1]-pd.Timedelta(days=3)].resample('1h').agg(agg).dropna()
    if h is None or not len(h) or 'volume' not in h.columns:                 # 9.0: from 2013, with volume, one year at a time (bounded memory)
        parts=[m[(m.index>=pd.Timestamp(f'{y_}-01-01',tz='UTC'))&(m.index<pd.Timestamp(f'{y_+1}-01-01',tz='UTC'))].resample('1h').agg(agg).dropna() for y_ in range(2013,m.index[-1].year+1)]
        h=pd.concat([p_ for p_ in parts if len(p_)])
    else: h=pd.concat([h[h.index<tail.index[0]],tail])
    BHX['h']=h; HLT.research_checkpoint(); ev=BRN.step(h); HLT.research_checkpoint()      # V0.11 F3 fix round (FB-13): between its parts
    try:
        if P9.need_train(h.index[-1]) and (not BHX.get('p9_busy') or time.time()-BHX.get('p9_t',0)>7200):      # 9.9.8: a launch that gave up (memory) left the flag set until restart
            BHX['p9_busy']=True; BHX['p9_t']=time.time(); JOBS.thread('path9_train',path9_train_job,wait=1800,tries=3)
        try: hv_=harvest_inputs(CUR['pr']) if CUR.get('pr') is not None else None
        except Exception: hv_=None
        P9.step(h.iloc[-1500:],hv=hv_)
        done_=h.iloc[:-1]
        for B_ in (AIB,AIL): B_.step_plans(lambda t0: P9._bars(done_,t0),h.index[-1],float(h.open.iloc[-1]),PM.resolve)
        for b_ in list(ACCTS.values()): b_.xp=P9.xp
    except Exception: log('engine9',traceback.format_exc()[-400:])
    HLT.research_checkpoint()
    try: ahz_hourly()
    except Exception: log('all horizons',traceback.format_exc()[-400:])
    HLT.research_checkpoint()
    # 9.9.4: each brain and each step on its own. In 9.9.3 one exception here (the grading, pandas 3: 'Cannot losslessly convert units' on a
    # fractional time) skipped the rest of the hour: no grading, no conditional plans, no hourly decision of either brain, from the first
    # expectation that came due on (seen on a real install: every hour from 02:02 on)
    try: px=float(S.get('price') or h.close.iloc[-1])
    except Exception: px=None
    brains_hourly(px)
    return ev
def brains_hourly(px):
    """9.9.4: the hourly steps of both brains, each on its own (see brain_shadow_job). Returns the steps that failed."""
    bad=[]
    for nm_,B_ in (('ai',AIB),('local',AIL)):
        for st_,fn_ in (('mark',lambda B_=B_: B_.mark(px)),('grade',lambda B_=B_: B_.grade(px_at_m)),('conds',lambda B_=B_: B_.step_conds(px))):
            if px is None and st_!='grade': continue
            try: fn_()
            except Exception: bad.append(f'{nm_} {st_}'); log('ai brain',nm_,st_,traceback.format_exc()[-400:])
    for nm_,B_,fn_ in (('ai',AIB,ai_decide),('local',AIL,ail_decide)):
        try:
            if B_.due(): fn_()
        except Exception: bad.append(f'{nm_} decide'); log('ai brain',nm_,'decide',traceback.format_exc()[-400:])
    return bad
def path9_train_job():
    """9.0: the forecasting and planning models, once a week, at the size the memory allows."""
    try:
        h=BHX.get('h')
        if h is None: raise RuntimeError('אין עדיין נרות שעה')
        HLT.research_checkpoint(); P9.fee=harvest_fee(); r=P9.do_train(h,scale=HLT.scale()); log('engine9 trained',r); HLT.research_checkpoint()      # V0.11 F3 fix round (FB-13)
        try: P9.step(h.iloc[-1500:])                      # the first forecast at once, not at the next hour
        except Exception: log('engine9 first step',traceback.format_exc()[-300:])
        return r
    finally: BHX['p9_busy']=False
def ts_sec(t):
    """9.9.4: a time in seconds (time.time() is fractional) as a whole-second UTC Timestamp. With pandas 3 the minute index is in seconds
    ('s'), and searchsorted with a nanosecond Timestamp raises 'Cannot losslessly convert units'."""
    return pd.Timestamp(int(math.floor(float(t))),unit='s',tz='UTC')
def px_at_m(t):
    mm=CUR.get('m')
    if mm is None or not len(mm): return None
    ts=ts_sec(t)
    if ts>mm.index[-1]: return None
    i=mm.index.searchsorted(ts); return float(mm.close.iloc[min(i,len(mm)-1)])
def hz_ctx(v_):
    """9.9.4/9.9.5: the brains' view of every horizon: (AllHz.digest, AllHz.summary_lines = a dict trend/meanrev/vol/risk, the DVOL lines).
    9.9.5 kept the dict as it is (a list in its place broke the local brain) and gives the DVOL ranges their own key."""
    import allhz as AHM
    hz_=hl_=dvb_=None
    try: hz_=AHM.AllHz.digest(v_)
    except Exception: pass
    try: hl_=AHM.AllHz.summary_lines(v_)
    except Exception: pass
    if isinstance(v_,dict) and ES('dvol_bands'):
        try:
            import dvolband as DVB; dvb_=DVB.lines(v_.get('dvol')) or None
        except Exception: dvb_=None
    return hz_,hl_,dvb_
def ai_ctx():
    """8.3: everything the AI brain reads, as numbers."""
    pr=CUR.get('pr') or {}; mk={}
    try:
        d=pr['d']; d=d[(d.index+pd.Timedelta(days=1))<=pd.Timestamp.now(tz='UTC')]; c=d.close; px=float(S.get('price') or c.iloc[-1])
        mk=dict(price=round(px,1),**{f'ret_{k}d_pct':round((px/float(c.iloc[-k])-1)*100,2) for k in (1,7,30,90,365) if len(c)>k},vol30_daily_pct=round(float(np.log(c).diff().tail(30).std()*100),2),
                ma200_dist_pct=round((px/float(c.tail(200).mean())-1)*100,1),pos90=round((px-float(c.tail(90).min()))/max(1e-9,float(c.tail(90).max()-c.tail(90).min())),2),dd_from_ath_pct=round((px/float(c.max())-1)*100,1))
    except Exception: pass
    try: mk['v7_core_target']=round(float(CUR['r7']['days'].target.iloc[-1]),4)          # 9.1: V7's own target today, also when no real account is on
    except Exception: pass
    try:                                                                                 # V0.05: the size of the next move (not its direction), and whether it is alive
        mg_=(x28_file('state/magnitude.json','magnitude') or {}).get('sources') or {}
        if mg_: mk['move_size_forecast']={k_:dict(p_above_median=(v_.get('today') or {}).get('p'),expected_vol_pct=(v_.get('today') or {}).get('pred_pct'),median_vol_pct=(v_.get('today') or {}).get('thr_pct'),alive=v_.get('alive'),days=v_.get('h')) for k_,v_ in mg_.items()}
    except Exception: pass
    try:                                                                                 # 9.2: V7's own short as a share of its account (the local brain takes half: R6b)
        D7_=CUR['r7']['days']; sb_=float(D7_.short_btc.iloc[-1] or 0); mk['v7_short_frac']=round(min(1.,max(0.,sb_*float(mk.get('price') or 0)/float(D7_.value.iloc[-1]))),4) if sb_>0 else 0.
    except Exception: pass
    try: pv=plan_view(); pl=dict(levels=pv.get('levels'),core=pv.get('core'),harvest_buys=(pv.get('ladder') or {}).get('buys',[])[:4],harvest_sells=(pv.get('ladder') or {}).get('sells',[])[:6],protection=pv.get('protection'))
    except Exception: pl=None
    try: fc=PLG.summary(HOME)
    except Exception: fc=None
    lv=LOOP.view(); fam=[dict(key=f['key'],label=f['label'],m7=f.get('m7'),m28=f.get('m28'),verdict=f.get('verdict')) for f in lv['families']]
    b_=ACCTS.get('main') or LVB; acc=None; hv=None
    if b_:
        st_=b_.status or {}; acc=dict(mode=b_.st.get('mode'),equity=st_.get('equity'),pnl_pct=st_.get('pnl_pct'),core=b_.st.get('core'),core_mode=b_.st.get('core_mode'),halts=b_.st.get('halts'))
        h_=st_.get('harvest') or {}; hv=dict(mode=h_.get('mode'),real=(h_.get('real') or {}).get('stats'),shadow=(h_.get('shadow') or {}).get('stats'))
    res={k:dict(name=v['name'],verdict=v['verdict']) for k,v in research_verdicts().items()}
    res.update({'R1':'V7/V8 בספוט עם 0% בחלון השורט: לא עבר','R2':'יציאה בירידה מתחת לרמה: לא עבר','R3':'קציר טווח: עבר','R4':'מצבים דומים כל שעה: לא עבר','lab':'386 כללים על כל הדקות: 0 עברו'})
    try: e9=P9.brief()
    except Exception: e9=None
    bk=[dict(name=b_['name'],rule=b_['rule'],now=b_.get('now'),live=b_.get('live'),test=(b_.get('test') or {}).get('verdict')) for b_ in AIB.st.get('book',[])]
    try: ev_=dict(now=EVT.now(),upcoming=[{k_:e_.get(k_) for k_ in ('t','kind','name','mult','in_h')} for e_ in EVT.upcoming(None,14,UEV.rows)][:8],clock_now=EVT.clock_at(event_clock()))
    except Exception: ev_=None
    try:
        fv_=future_view(); fut=dict(price=fv_.get('price'),account=fv_.get('with_harvest') or fv_.get('hold'),loss=fv_.get('loss'),gain=fv_.get('gain'),sigma_now_pct=fv_.get('sigma_now_pct'),calibration=fv_.get('calibration'),forward=fv_.get('forward')) if fv_.get('ok') else None
    except Exception: fut=None
    try: er_=ERR.digest(ERR.view(HOME))
    except Exception: er_=None
    try: pm_=PMG.digest(PMG.view(HOME))
    except Exception: pm_=None
    try: st_=STP.digest(STC.get('v'))
    except Exception: st_=None
    d99={}
    for k_,fn_ in (('factory',lambda: fac().digest()),('playbook',lambda: PBK.digest(playbook_view())),('ranges',lambda: {f'{k2}h':v2 for k2,v2 in (R99.get('ranges') or {}).items()}),
                   ('stress',lambda: STR.digest(R99.get('stress'))),('learning',lambda: lrn().digest())):
        try: d99[k_]=fn_()
        except Exception: d99[k_]=None
    hz_=hz_lines=rk_=dvb_=None
    try: hz_,hz_lines,dvb_=hz_ctx(ahz_view())
    except Exception: pass
    try: rk_=[dict(part=r_['name'],cat=r_['cat'],grade=r_['grade'],score=r_['score'],state=r_.get('state')) for r_ in audit_now()['rows']][:40]     # 9.9.4: the ranking page (V0.11 stage 1: computed here, in the AI brain's job)
    except Exception: pass
    try: cn_=CNS.digest(consensus_now())
    except Exception: cn_=None
    try: d99['x28']=x28_digest()                             # 9.9.24: measured percents, the learner of the 28 frames, the gap audit, the lessons, the stamp
    except Exception: d99['x28']=None
    try: d99['news']=[{k_:r_.get(k_) for k_ in (('t','source','he','severity') if EN('security')!='off' else ('t','source','he','severity','title'))} for r_ in NEWS.recent(12)]      # V0.11 S2D (X7 S11): the kind, the severity, the source and the time; a title is outside text
        # V0.03: the news, context only
    except Exception: d99['news']=None
    if EN('privacy')!='off': acc,hv,fut,pm_,pl=(PRV.clean(x_) if isinstance(x_,(dict,list)) else x_ for x_ in (acc,hv,fut,pm_,pl))      # V0.11 S2D (X6): no amounts of the account go to a brain outside this computer; percents and states do (fix round FIND, S2D-D4: the plan box too, it holds the lots of the harvest)
    return scrub_ai('brain',dict(consensus=cn_,market=mk,plan=pl,forecasts=fc,research=res,families=fam,account=acc,harvest=hv,engine9=e9,rulebook=bk,events=ev_,registry=REG.digest(),future=fut,errors=er_,portfolio=pm_,steps=st_,
                horizons=hz_,horizons_lines=hz_lines,dvol_bands=dvb_,ranking=rk_,**d99),None)          # V0.11 S2D second fix round: and the last sweep
def ai_decide(force=False):
    px=float(S.get('price') or 0)
    if not px: return {'ok':False,'error':'אין מחיר עדיין'}
    r=AIB.decide(ai_ctx(),px,force=force,local_fn=LBR.decide,tool_fn=ai_tool_out)
    if r.get('ok'):                                            # 9.1: a decision far from an active rule of the rule book is flagged
        bad=[b_['name'] for b_ in AIB.st.get('book',[]) if (b_.get('now') or {}).get('active') and abs(r['decision']['exposure']-b_['now']['exposure'])>.25]
        if bad: r['decision']['contradicts']=bad; AIB.save()
    for rule in (r.get('rules') or []):
        ok_,err_,R_=RT.validate(rule)
        h_=ANA.add_hypothesis(str(rule.get('name') or 'כלל של מוח AI'),json.dumps(R_ or rule,ensure_ascii=False),str(rule.get('why') or ''),'מבחן אוטומטי מ-2022 (ruletest)',source='מוח AI')
        if h_ and ok_: JOBS.thread('ruletest',ruletest_job,h_['id'],R_,wait=600,tries=2,exclusive=False)
        elif h_: h_['status']='נפסל: '+err_; ANA.save()
    if r.get('ok'): P9.xp('ai_decision',**{k_:r['decision'].get(k_) for k_ in ('id','px','exposure','short','harvest','expect','views','why','source','tools')})
    log('ai brain','decided' if r.get('ok') else r.get('error')); return r
def onchain_live():
    """9.2: the on-chain features of the rich model: the frozen file, continued by the collector's live file where it has the same metrics."""
    cm=pd.read_csv(f'{HOME}/frozen/cm_btc.csv',parse_dates=['time']).set_index('time'); cm.index=cm.index.tz_localize('UTC'); cols=['CapMVRVCur','HashRate','AdrActCnt']; cm=cm[cols].dropna(how='all')
    try:
        lv=pd.read_csv(f'{HOME}/data/collect/cm_live.csv',parse_dates=['time']).set_index('time'); lv.index=lv.index.tz_localize('UTC') if lv.index.tz is None else lv.index
        lv=lv[[c_ for c_ in cols if c_ in lv.columns]].apply(pd.to_numeric,errors='coerce'); lv=lv[lv.index>cm.index[-1]]
        if len(lv): cm=pd.concat([cm,lv.reindex(columns=cols)])
    except Exception: pass
    return PM.onchain_frame(cm)
def event_clock():
    """The volatility clock from the hourly bars in memory, once a day."""
    h_=BHX.get('h'); day=time.strftime('%Y-%m-%d',time.gmtime())
    if h_ is None or not len(h_): return None
    if EVC['day']!=day or EVC['clock'] is None: EVC.update(day=day,clock=EVT.clock(h_))
    return EVC['clock']
def r9y(key):
    try: return json.load(open(f'{HOME}/research_9.2/r9y.json',encoding='utf-8')).get(key)
    except Exception: return None
def events_view():
    fl=None
    try:
        r_=r9y('R25') or {}; fl=r_.get('fed_days')
    except Exception: pass
    ck_=event_clock(); return dict(EVT.view(None,UEV.rows,None,fl),clock=ck_,clock_now=EVT.clock_at(ck_),news=NEWS.view())      # V0.03: the news (context only)
def fmap_orders(b_,px):
    """Every resting order whose chance of being reached the map should give: the harvest's buys and sells, and the account's open orders."""
    out=[]
    try:
        pv=plan_view(); lad=pv.get('ladder') or {}
        for x_ in (lad.get('buys') or [])[:6]: out.append(dict(side='buy',price=x_['price'],usd=x_.get('usd'),label=f"קציר: קנייה {x_['n']}"))
        for x_ in (lad.get('sells') or [])[:8]: out.append(dict(side='sell',price=x_['price'],usd=x_.get('usd'),label=f"קציר: מכירת מנה {x_['lot']}"))
    except Exception: pass
    try:
        for cid,o_ in ((b_.st.get('orders') or {}).items() if b_ else []):
            if not o_.get('final') and o_.get('price') and o_.get('sleeve')=='core': out.append(dict(side=o_.get('side'),price=float(o_['price']),usd=None,label='ליבה: פקודה פתוחה'))
    except Exception: pass
    return out
def future_view(force=False):
    """9.2: the map of the future for the main real account (futuremap.py), rebuilt at most every 15 minutes."""
    pr=CUR.get('pr')
    if pr is None: return {'ok':False,'error':'הנתונים עוד נטענים'}
    b_=ACCTS.get('main') or LVB; d=pr['d']; d=d[(d.index+pd.Timedelta(days=1))<=pd.Timestamp.now(tz='UTC')]
    q=(b_.last_quote if b_ else None) or {}; px=float(q.get('mid') or S.get('price') or d.close.iloc[-1]); key=str(d.index[-1])
    if not force and FMC['view'] is not None and time.time()-FMC['t']<900 and FMC['key']==key: return FMC['view']
    bal=(b_.last_bal if b_ else None) or {}; usd=float(((bal.get('USD') or {}).get('total')) or 0.); btc=float(((bal.get('BTC') or {}).get('total')) or 0.); hv=None; paper=False
    if usd+btc*px<=0:                                    # no real balance to read: the map is drawn for 1,000 dollars at V7's core target, and says so
        try: tg_=float(CUR['r7']['days'].target.iloc[-1])
        except Exception: tg_=.5
        usd=1000.*(1-tg_); btc=1000.*tg_/px; paper=True
    if b_ and not paper:
        h_=b_.st.get('harvest') or {}; P=(b_.plan or {}).get('harvest') or {}; stt=h_.get('real') if h_.get('mode') in ('real','paused') else None
        if stt and P.get('vol'): hv=dict(state=stt,vol=P['vol'],params=dict(k=P.get('k',1.),m=P.get('m',2.),widen=P.get('widen',1.)),real=h_.get('mode')=='real')
    out=FM.build(d,px,usd,btc,hv=hv,orders=fmap_orders(b_,px)); out['paper']=paper; out['account']=(b_.name if b_ and not paper else None)
    try:                                                    # 9.9.1: the future map's 1/7/30-day bands go into the horizons' record, graded like R62 and R53
        fan_={int(r_[0]):r_ for r_ in (out.get('fan') or [])}; bb_={h_:HZM.future_q10_q90(fan_[d_][1],fan_[d_][2],fan_[d_][4],fan_[d_][5]) for d_,h_ in ((1,1440),(7,10080),(30,43200)) if d_ in fan_}
        if bb_: hzm().record_model('future',str(pd.Timestamp.now(tz='UTC').floor('min'))[:16],float(px),bb_)
    except Exception: log('horizons future',traceback.format_exc()[-300:])
    out['calibration']=r9y('R24b') or r9y('R24'); out['forward']=dict(zip(('score','text'),AUD.fmap_live(fmap_track())))
    try: out['events']=dict(now=EVT.now(),upcoming=EVT.upcoming(None,14,UEV.rows)[:8])
    except Exception: pass
    FMC.update(t=time.time(),view=out,key=key); return out
FMT=f'{HOME}/state/futuremap.json'
def fmap_track(day=None,px=None):
    """The map's forward record: once a day its 10%-90% band for the price 7 days later is written down; a band whose day has come gets the price that happened."""
    try: T=json.load(open(FMT,encoding='utf-8'))
    except Exception: T=[]
    if day is None: return T
    ch=False
    for x_ in T:
        if x_.get('real') is None and x_['due']<=day and px: x_['real']=round(float(px),1); ch=True
    if not any(x_['day']==day for x_ in T):
        v_=future_view(force=True)
        if v_.get('ok') and '7' in v_['price']: T.append(dict(day=day,px=v_['px'],lo=v_['price']['7']['q10'],hi=v_['price']['7']['q90'],due=str((pd.Timestamp(day)+pd.Timedelta(days=7)).date()),real=None)); ch=True
    if ch:
        T=T[-800:]; open(FMT+'.tmp','w',encoding='utf-8').write(json.dumps(T)); os.replace(FMT+'.tmp',FMT)
    return T
def plan_outcomes(off,tp,sl):
    """The history of one limit plan (buy `off` below the hour's open, target, stop; the engine's own rules) from 2022: over all hours and in the market cell of now."""
    h_=BHX.get('h')
    if h_ is None or len(h_)<2000: return dict(error='נרות השעה עוד נטענים')
    off=min(.05,max(.001,float(off)/100)); tp=min(.1,max(.002,float(tp)/100)); sl=min(.1,max(.002,float(sl)/100)); fee=harvest_fee()
    O_,H_,L_,C_=(h_[c_].values.astype(np.float64) for c_ in ('open','high','low','close')); cls,pn,_=PM.plan_label(O_,H_,L_,C_,off,tp,sl,PM.TF,PM.TH,fee,PM.SLIP); idx_=h_.index
    ok_=(cls>=0)&(idx_>=pd.Timestamp('2022-01-01',tz='UTC'))
    def stat(mk_):
        n_=int(mk_.sum()); f_=mk_&(cls>0)
        if n_<50: return dict(hours=n_)
        dm=pd.Series(pn[f_],index=idx_[f_].floor('D')).groupby(level=0).mean(); t_=float(dm.mean()/dm.std()*math.sqrt(len(dm))) if len(dm)>2 and dm.std()>0 else 0.
        return dict(hours=n_,fill_pct=round(float(f_.sum()/n_*100),1),target_pct=round(float((mk_&(cls==1)).sum()/n_*100),1),stop_pct=round(float((mk_&(cls==2)).sum()/n_*100),1),timeout_pct=round(float((mk_&(cls==3)).sum()/n_*100),1),
                    mean_net_filled_pct=round(float(pn[f_].mean()*100),3) if f_.any() else None,t_daily=round(t_,2))
    out=dict(plan=dict(off_pct=off*100,tp_pct=tp*100,sl_pct=sl*100,fee_pct=round(fee*100,3),rest_h=PM.TF,hold_h=PM.TH),all=stat(ok_))
    try:
        cell=(P9.st.get('now') or {}).get('cell')
        if cell and P9.M is not None:
            F_=PM.features(h_); cells=np.array([PM.cell_of(v_,r_,hh_,P9.M['vt']) if np.isfinite(v_) and np.isfinite(r_) else '' for v_,r_,hh_ in zip(F_.v24.values,F_.r168.values,idx_.hour)])
            out['cell_now']=dict(cell=PM.cell_text(cell),**stat(ok_&(cells==cell)))
    except Exception: pass
    return out
def ai_tool(name,inp):
    """9.2: the tools the AI brain (and the user, on the AI page) may run. Each one only reads and computes."""
    inp=inp or {}
    if name=='rule_test':
        ok_,err_,R_=RT.validate(inp.get('rule'))
        if not ok_: return dict(error=err_)
        D_=rt7_frame()
        if D_ is None or not len(D_): return dict(error='ימי V7 עוד נטענים')
        o_=RT.test(R_,D_,trial=rt_run('ai_tool',R_,D_)); A_=o_.get('2022+') or {}
        return dict(passed=o_.get('passed'),verdict=o_.get('verdict'),final=A_.get('final'),base=A_.get('base'),t=A_.get('t'),dd=A_.get('dd'),base_dd=A_.get('base_dd'),active_pct=A_.get('active_pct'),years_better=A_.get('years_better'),error=o_.get('error'))
    if name=='level_chance':
        pr=CUR.get('pr')
        if pr is None: return dict(error='הנתונים עוד נטענים')
        d=pr['d']; d=d[(d.index+pd.Timedelta(days=1))<=pd.Timestamp.now(tz='UTC')]; px=float(S.get('price') or d.close.iloc[-1]); p_=float(inp.get('price') or 0)
        if p_<=0: return dict(error='מחיר לא תקין')
        v_=FM.build(d,px,0.,0.,orders=[dict(side='buy' if p_<px else 'sell',price=p_,label='שאלה')],n=2000); r_=(v_.get('reach') or [{}])[0]
        return dict(price_now=round(px,1),level=p_,dist_pct=r_.get('dist_pct'),touch_within_1d_pct=r_.get('p1'),touch_within_7d_pct=r_.get('p7'),touch_within_30d_pct=r_.get('p30'),median_days_when_reached=r_.get('median_days'),
                    note='סיכוי להגיע למחיר, לא כיוון. כיול המפה (R24b): הטווח של 10% עד 90% הכיל את המציאות 79.7% ל-7 ימים ו-78.0% ל-30.')
    if name=='history_full':
        h_=x28_file('state/hist28.json','hist') or {}
        return dict(ok=h_.get('ok'),minutes=h_.get('minutes'),days=h_.get('days'),last=h_.get('last'),verify=h_.get('verify'),frames={k_:(v_ or {}).get('candles') for k_,v_ in (h_.get('frames') or {}).items()}) if h_ else dict(error='המאגר המלא עוד לא נבנה')
    if name=='measured':
        sm_=x28_summ()
        if not sm_: return dict(error='המדידה עוד לא רצה')
        if inp.get('tf'): return MSR.realizable(sm_,TF28.name_of(inp.get('tf')) or '1d',float(inp.get('usd') or 100.))
        return dict(headline=sm_.get('headline'),bar=sm_.get('bar'),order=sm_.get('order'),frames=x28_realizable(sm_)['frames'],learner=L28.digest(x28_l28()))
    if name=='gap': v_=GAP.view(HOME); return dict(lines=GAP.digest(v_),ledger=((v_.get('ledger') or {}).get('rows') or [])[:15],by_stage=(v_.get('opportunities') or {}).get('by_stage'))
    if name=='lessons':
        v_=lessons_view(); return dict(lines=LSN.digest(v_),mode=v_.get('mode'),in_force=v_.get('in_force'),repeats=v_.get('repeats'),plan=v_.get('plan'))
    if name=='candle_inside':
        q_=dict(tf=str(inp.get('tf') or 'h1'),t=inp.get('t'),depth=inp.get('depth') or 2,mode=inp.get('mode') or 'tree'); return candlex_view(lambda k_: q_.get(k_))
    if name=='plan_outcomes': return plan_outcomes(inp.get('off_pct') or 1,inp.get('tp_pct') or 2,inp.get('sl_pct') or 2)
    if name=='research': return dict(found=[{k_:t_[k_] for k_ in ('id','ver','name','q','gate','result','passed','use')} for t_ in REG.search(inp.get('query'))][:8],summary=REG.summary())
    if name=='events': return dict(now=EVT.now(),upcoming=[{k_:e_.get(k_) for k_ in ('t','kind','name','mult','in_h','note')} for e_ in EVT.upcoming(None,14,UEV.rows)],clock_now=EVT.clock_at(event_clock()))
    if name=='family_record':
        f_=next((x_ for x_ in LOOP.view()['families'] if x_['key']==str(inp.get('key'))),None)
        return {k_:f_.get(k_) for k_ in ('key','label','days','first','verdict','why','test','m7','m28')} if f_ else dict(error='אין משפחה כזו',keys=[x_['key'] for x_ in LOOP.view()['families']])
    if name=='errors':
        v_=ERR.view(HOME); p_=str(inp.get('part') or '')
        if p_ in ('forecasts','where','trades','execution','research','shrink','ideas'):
            x_=v_.get(p_); return dict(part=p_,made=v_.get('made'),data=(x_[:20] if isinstance(x_,list) else x_))
        return ERR.digest(v_)
    if name in ('factory','playbook','targets','ranges','stress','learning','execution','ready','horizons','tfsim','liqmap','books','family_split','pathwin'):
        fn_=dict(factory=factory_view,playbook=playbook_view,targets=targets_view,ranges=ranges_view,stress=stress_view,learning=learning_view,execution=execution_view,ready=ready_view,
                 horizons=horizons_view,tfsim=tfsim_view,liqmap=liq_view,books=books_view,family_split=family_split_view,pathwin=lambda: pathwin_view(lambda k_: str(inp.get(k_) or '') or None))[name]; v_=fn_()
        js_=json.dumps(jclean(v_),ensure_ascii=False,default=str)
        return json.loads(js_) if len(js_)<24000 else dict(trimmed=True,keys=list(v_.keys()) if isinstance(v_,dict) else None,head=js_[:20000])
    if name=='portfolio':
        v_=PMG.view(HOME); l_=v_.get('last')
        if not l_: return dict(ok=False,why='מנהל התיק רץ פעם ביום; עוד אין רשומה')
        return dict(day=l_.get('day'),action=l_.get('action'),questions=[dict(q=q_['q'],a=q_['a'],n=q_.get('n')) for q_ in l_.get('questions') or []],
                    sleeves=[{k_:s_.get(k_) for k_ in ('he','tests','state','weight','why')} for s_ in l_.get('sleeves') or []],checks=l_.get('checks'),warnings=l_.get('warnings'))
    if name=='steps':
        v_=steps_view()
        if not v_.get('ok'): return v_
        return dict(price=v_.get('price'),rows=[{k_:r_.get(k_) for k_ in ('name','kind','steps','leg','leg_size_pct','from_extreme_pct','up_median_pct','down_median_pct','live_long','shuffled_hit_pct','research','open_event')} for r_ in v_['rows'] if r_.get('ok')],
                    f2=v_.get('f2'),research='R48 (קנייה חוזרת אחרי תיקון), R49 (גם בעמלה 0%) ו-R50 (המשך המדרגה מול נרות מעורבבים) נכשלו. המדרגות מזוהות ונמדדות, לא נסחרות.')
    if name=='timeframes':
        v_=tf_view()
        if not v_.get('ok'): return v_
        return dict(price=v_.get('price'),levels=[{k_:r_.get(k_) for k_ in ('name','mode','low','high','pos_pct','ret_pct','state','band_pct','covers_cost')} for r_ in v_['levels']],
                    zigzag=[{k_:z_.get(k_) for k_ in ('thr_pct','legs_per_year','median_leg_pct','cur_dir','cur_size_pct','cur_pctile')} for z_ in v_['zigzag']],
                    research='R38 ו-R39: מדקה עד 4 שעות כל השיטות הפסידו את רוב הכסף בעלויות; מעל יום אף מקרה לא עבר את שומר המזל, ואף אחד לא הגיע ל-V7.',seconds=(v_.get('seconds') or {}).get('rows'))
    if name=='experience':
        kind=str(inp.get('kind') or ''); cnt={}; last=[]
        try:
            for fn_ in sorted(os.listdir(f'{HOME}/state/experience'))[-3:]:
                for ln_ in open(f'{HOME}/state/experience/{fn_}',encoding='utf-8'):
                    try: r_=json.loads(ln_)
                    except Exception: continue
                    cnt[r_.get('kind')]=cnt.get(r_.get('kind'),0)+1
                    if kind and r_.get('kind')==kind: last=(last+[r_])[-10:]
        except Exception: pass
        return dict(counts_last_3_months=cnt,last=last)
    return dict(error='אין כלי כזה')
def ai_tool_out(name,inp):
    """V0.11 S2D second fix round (X6): ai_tool for a cloud model: the answer of a tool that reads an account is cleaned like an account's file, and every
    answer is swept (the page's own button runs ai_tool itself: its answer stays on this computer)"""
    return scrub_ai('aitool_'+str(name),ai_tool(name,inp),name not in PRVM.TOOL_PUBLIC)
def v7_frame(r7=None):
    """V7's days with the day's prices, in the shape of the research files (o, h, c, value, target in %, short in BTC)."""
    r7=r7 or CUR.get('r7'); pr=CUR.get('pr')
    if not r7 or pr is None or r7.get('days') is None: return None
    D=r7['days']; d=pr['d']; idx=D.index
    return pd.DataFrame(dict(o=d.open.reindex(idx),h=d.high.reindex(idx),c=d.close.reindex(idx),value=D.value,target=D.target*100,short=D.short_btc),index=idx).dropna(subset=['o','c'])
RT7={'day':None,'frame':None}
def ail_decide():
    """9.1: the local brain's own decision (no connection needed), every 4 hours, on its own paper account."""
    px=float(S.get('price') or 0)
    if not px: return {'ok':False,'error':'אין מחיר עדיין'}
    r=AIL.decide(ai_ctx(),px,force=True,local_fn=LBR.decide)
    if r.get('ok'): P9.xp('local_decision',**{k_:r['decision'].get(k_) for k_ in ('id','px','exposure','expect','why')})
    return r
def rt7_frame():
    """V7 from 2016 in the research shape, once a day (the frozen code of the history page)."""
    if CUR.get('pr') is None: return None
    if RT7['day']!=CUR.get('day') or RT7['frame'] is None:
        r7h=decide_v7(CUR['m'],CUR['pr'],'2016-01-01',CUR['I'],CUR['F'],hist=True); RT7.update(day=CUR.get('day'),frame=v7_frame(r7h))
    return RT7['frame']
def book_add(h_,why):
    """9.1: a rule enters the rule book (it passed the bot's test, or the user adopted it)."""
    B=AIB.st.setdefault('book',[])
    if any(b_['id']==h_['id'] for b_ in B): return False
    B.append(dict(id=h_['id'],name=h_.get('name') or 'כלל',rule=json.loads(h_['rule']),adopted=time.strftime('%Y-%m-%d',time.gmtime()),why=why,test=h_.get('result'),now=None,live=None)); AIB.st['book']=B[-30:]; AIB.save(); return True
def book_refresh():
    """Once a day: is each rule of the book active today, the BTC share it implies, and its record against V7's core since it was adopted."""
    B=AIB.st.get('book') or []
    if not B: return
    D=rt7_frame()
    for b_ in B:
        try: b_['now']=RT.now(b_['rule'],D); b_['live']=RT.since(b_['rule'],D,b_['adopted'])
        except Exception: log('book',traceback.format_exc()[-200:])
    AIB.save()
def audit_view():
    """9.1: the ranking and the audit. V0.11 stage 1 (FB-3): answered from its saved result (heavy_view; engine_safety.views_cached)."""
    return heavy_view('audit')
def audit_now():
    """9.1: the ranking and the audit (audit.py), computed now."""
    lv=LOOP.view(); fams={f['key']:f for f in lv['families']}; b_=ACCTS.get('main') or LVB
    try: tr=json.load(open(f'{HOME}/app/test_results.json',encoding='utf-8'))
    except Exception: tr={}
    infra=dict(tests_total=tr.get('_total'),tests_fail=sum(v.get('fail',0) for k,v in tr.items() if not k.startswith('_')) if tr else None,job_fails=sum(int(j.get('fails') or 0) for j in JOBS.jobs.values()),
               restarts=sum(v['restarts'] for v in SUP.view().values()),halts=', '.join(h_['kind'] for h_ in (b_.st.get('halts') or [])) if b_ else '')
    xl={'fmap':AUD.fmap_live(fmap_track())}
    try:
        r_=((S.get('shrink1d') or {}).get('record') or {}).get('last90')
        if r_: xl['dir1d_c2']=(35 if r_['skill_c2_pct']>1 else (25 if r_['brier_c2']<r_['brier_raw'] else 10),f"90 ימים: Brier {r_['brier_c2']} מול {r_['brier_raw']} בלי התיקון")
    except Exception: pass
    out=AUD.rank(fams,P9.skill(),infra,xl)
    for k_,fn_ in (('capture',lambda: AUD.capture(LOOP.st['ledger'])),('scales',lambda: AUD.scales(HOME))):     # 9.9.4: a failing part leaves the ranking on the page
        try: out[k_]=fn_()
        except Exception: out[k_]=[]; log('audit',k_,traceback.format_exc()[-300:])
    out['registry']=REG.summary(); out['registry_bad']=REG.view(HOME)['bad']; out['alloc']=LOOP.st.get('alloc')
    try: out['orders']=AUD.order_whatif(b_.st.get('orders') if b_ else {},CUR.get('m'))
    except Exception: out['orders']=dict(rows=[],n=0); log('audit orders',traceback.format_exc()[-300:])
    try: out['obmodel']=json.load(open(f'{HOME}/state/obmodel.json',encoding='utf-8'))
    except Exception: out['obmodel']=None
    out['regret']=P9.view()['regret']; out['fee_pct']=round(harvest_fee()*100,3); return out
def rt_run(by_,rule,D_,hid=None):
    """V0.11 stage 1 (MB1B, X2, enforce.hygiene): a rule test is a research run: registered in the trial register before it runs, under the
    hash of the rule, the data window and ruletest.py, labelled exploratory (a rule of the AI or the analyst has no committed PREREG);
    reruns are counted too. Off: not counted (stage 0). A failure to count never stops the test."""
    if TRLM.hygiene()=='off': return None
    try: return TRLM.begin_run(TRL,'rule_test',str((rule or {}).get('name') or hid or 'rule')[:120],by_,dict(rule=rule,hid=hid),window=(str(D_.index[0])[:10],str(D_.index[-1])[:10]),code_files=[RT.__file__],label='exploratory')
    except Exception: log('trials',traceback.format_exc()[-300:]); return None
def ruletest_job(hid,rule):
    """8.3: V7 from 2016 once a day (the same frozen code as the history page), then the rule against it."""
    if CUR.get('pr') is None: raise RuntimeError('הנתונים עוד נטענים')
    days=rt7_frame()
    if days is None or not len(days): raise RuntimeError('אין ימי V7')
    HLT.research_checkpoint()                                # V0.11 F3 fix round (FB-13)
    out=RT.test(rule,days,trial=rt_run('analyst',rule,days,hid)); h_=next((x for x in ANA.st['hypotheses'] if x['id']==hid),None)
    if h_ is not None:
        A_=out.get('2022+') or {}
        h_['status']=('עבר: נכנס לצל' if out.get('passed') else 'לא עבר') if out.get('ok') else 'נפסל: '+str(out.get('error'))
        h_['result']=dict(final=A_.get('final'),base=A_.get('base'),t=A_.get('t'),dd=A_.get('dd'),base_dd=A_.get('base_dd'),active_pct=A_.get('active_pct'),verdict=out.get('verdict'))
        if out.get('passed'): book_add(h_,'עבר את המבחן של הבוט')
        ANA.save()
    return out
def attrib_daily(day,px,exps):
    """V0.05 (attrib.py): the main account's holdings at the day's close, then the breakdown of its gap to V7 (interest, a different share
    of bitcoin, fees, the rest) over 7 days, 30 days and all, written to state/attrib.json"""
    b_=ACCTS.get('main') or LVB
    if not b_ or not px: return None
    st_=b_.status or {}; bal_=st_.get('balances') or {}; eq_=st_.get('equity'); btc_=float(((bal_.get('BTC') or {}).get('total')) or 0.)
    fees_=0.
    try:
        j_=pd.read_csv(f'{b_.dir}/journal.csv',usecols=['t','kind','fee'])
        fees_=float(pd.to_numeric(j_[(j_.kind.astype(str).str.contains('fill'))&(j_.t.astype(str).str[:10]==str(day)[:10])].fee,errors='coerce').fillna(0).sum())
    except Exception: pass
    R_=(b_.st.get('harvest') or {}).get('real') or {}; hvc_=float(R_.get('cash') or 0.) if (b_.st.get('harvest') or {}).get('mode') in ('real','paused') else 0.
    try: small_=(b_.explain(b_.last_quote or {}) or {}).get('state')=='too_small'
    except Exception: small_=None
    x7_=exps.get('v7'); xs_=exps.get('v7ns'); ATR.snapshot(f'{HOME}/state/attrib_days.jsonl',day,eq_,btc_,px,b_.hv_btc(),hvc_,None if x7_ is None else float(x7_)/100.,fees_,small_,v7ns_exposure=None if xs_ is None else float(xs_)/100.)
    v_=ATR.build(ATR.read(f'{HOME}/state/attrib_days.jsonl'),LOOP.series('real'),LOOP.series('v7'),LOOP.series('v7n'),v7ns=LOOP.series('v7ns'))
    v_['made']=round(time.time()); AIO.write_json(f'{HOME}/state/attrib.json',v_)
    return v_
MKX={'week':None}
def markouts_job():
    """V0.06: the markouts of every account's orders (markouts.py), daily; the week's cost report every Monday to Telegram"""
    if not ES('markouts',True): return
    for n_,b_ in list(ACCTS.items()):
        try:
            r_=MKO.run(b_.dir,HOME,px_at=px_at_m); rep_=MKO.report(b_.dir)
            wk_=time.strftime('%G-%V',time.gmtime())
            if n_=='main' and time.gmtime().tm_wday==0 and MKX['week']!=wk_ and rep_.get('sent'): MKX['week']=wk_; tg('🧾 '+MKO.text(rep_,fee_hidden=bool(ES('fee_display_min_move',True))))
        except Exception: log('markouts',n_,traceback.format_exc()[-300:])
def _cfg_sha():
    """the settings that make decisions, hashed (the keys, tokens and chat ids left out)"""
    try:
        c_={k_:v_ for k_,v_ in conf.items() if not any(w_ in str(k_).lower() for w_ in ('token','secret','key','chat','password','port'))}
        return hashlib.sha256(json.dumps(c_,sort_keys=True,default=str).encode('utf-8')).hexdigest()[:16]
    except Exception: return None
CFG_SHA=_cfg_sha()
VMX={'day':None}
def venue_meta_daily():
    """V0.06 (as-of): once a UTC day, what the exchange said about the pair and the fee (state/venue_meta.jsonl), so a study of a past day
    uses the minimum, tick, lot and fee that were in force that day"""
    d_=time.strftime('%Y-%m-%d',time.gmtime())
    if VMX['day']==d_: return
    b_=ACCTS.get('main') or LVB
    if not b_ or b_.st.get('mode')=='off': return
    VMX['day']=d_
    try:
        lim_=b_.venue.limits() if getattr(b_,'venue',None) is not None else None
        r_=dict(day=d_,limits=getattr(lim_,'raw',None),fee_stated=((b_.st.get('fee_daily') or [{}])[-1] or {}).get('raw'),fees=b_.st.get('fees'),order_types={k_:(b_.st.get('order_types') or {}).get(k_) for k_ in ('post_only','stop_limit')},gtd=b_.st.get('gtd'),code=PKG)
        with open(f'{HOME}/state/venue_meta.jsonl','a',encoding='utf-8') as f_: f_.write(json.dumps(r_,ensure_ascii=False,default=str)+'\n')
    except Exception as e_: log('venue meta',repr(e_)[:200])
GOVP=f'{HOME}/state/governance.json'
def gov_delay_on(): return bool(ES('gov_delay',True)) and float(cfgv('governance','delay_h',24))>0
def _gov_load():
    try: return json.load(open(GOVP,encoding='utf-8'))
    except Exception: return dict(pending={},done=[])
def _gov_save(G_):
    os.makedirs(os.path.dirname(GOVP),exist_ok=True); json.dump(G_,open(GOVP+'.tmp','w',encoding='utf-8'),ensure_ascii=False,indent=1); os.replace(GOVP+'.tmp',GOVP)
LWT=threading.local()          # V0.11 last checks (S2E-E1): in the thread of a POST: ended = the waiting requests its click ended; in the minute's thread: due = the request being applied
GOV_LK=threading.RLock()       # V0.10: one writer of governance.json at a time (a request, a cancel, the minute's apply); never held while an account's lock is taken
def gov_retry_min():
    """V0.10 (governance.retry_min, minutes; 0 = V0.09: one attempt): how long a due request to turn the harvest to real money is tried again,
    every minute, while it fails for a reason that can clear by itself (the answer's code in LV.HV_CLEARS: the dollars are still in a core
    chase between two orders or in the core's BTC, the exchange minimum moved with the price). A stopped account is refused at once, as before."""
    try: return max(float(cfgv('governance','retry_min',30) or 0),0.)
    except Exception: return 0.
def _gov_acct(kind):
    """V0.10: the account a request of this kind belongs to ('harvest_real:<name>'), or None (a kind of no account: the AI authority)"""
    k_=str(kind or ''); return (k_.split(':',1)[1] or None) if k_.startswith('harvest_real:') else None
def _gov_already(he,kind,p_):
    """V0.10: the answer to a request of a kind that already waits (its clock is kept)"""
    L_=(p_.get('args') or {}).get('route_limits') if isinstance(p_.get('args'),dict) else None          # V0.11 FINB (S2C-B2): its own numbers, not the ones of now
    if L_ and gov_route(kind): return dict(_gov_already(he,kind,{k_:v_ for k_,v_ in p_.items() if k_!='args'}),limits_he=route_he(gov_route(kind),L_))
    if p_.get('tries'):          # V0.10: it came due and is tried again every minute (gov_tick): said as it is, not "takes effect at" a past time
        return dict(ok=True,pending=True,already=True,kind=kind,at=p_.get('at_s'),asked=p_.get('asked_s'),
                    note=f'{he}: כבר ממתין מ-{p_.get("asked_s")}. הזמן שלו הגיע ב-{p_.get("at_s")} UTC, והבוט מנסה להפעיל אותו כל דקה עד {p_.get("until_s")} UTC ({p_.get("last_error") or ""}). אפשר לבטל בדף בקרה.')
    return dict(ok=True,pending=True,already=True,kind=kind,at=p_.get('at_s'),asked=p_.get('asked_s'),
                note=f'{he}: כבר ממתין מ-{p_.get("asked_s")} ונכנס לתוקף ב-{p_.get("at_s")} UTC. לחיצה נוספת לא מתחילה את 24 השעות מחדש. אפשר לבטל עד אז בדף בקרה.')
def no_amounts(x_,key_=''):
    """V0.11 stage 2, S2F fix round: a request's fields for the journal of overrides: every number whose field privacy.py takes for an amount becomes 'changed' (the
    field's name stays; {key, value} of a rule is judged by the rule's own name)"""
    if isinstance(x_,dict): return {k_: no_amounts(v_,str(x_['key']).split('.')[-1] if k_=='value' and isinstance(x_.get('key'),str) else str(k_)) for k_,v_ in x_.items()}
    if isinstance(x_,(list,tuple)): return [no_amounts(v_,key_) for v_ in x_]
    return 'changed' if x_ is not None and not isinstance(x_,bool) and PRVM.kind(key_)=='amount' else x_
def gov_request(kind,he,args,check=None,err=None,pre=None,over=None):
    """V0.06 (the research's risk governance): a change the user makes by hand that raises risk (the harvest in real money, the AI brain's
    authority; the one-decision in real money keeps its own clock) takes effect 24 hours later (governance.delay_h) and can be cancelled
    before; a change that lowers risk applies at once. The approval is checked now; nothing is changed now.
    V0.10: pre() names what would make the change fail when it comes due (the harvest: the account not live, no budget, too few free
    dollars), so it is refused now and not a day later where nobody looks (engine_safety.gov_pre_check); a request of a kind that is
    already waiting keeps its clock (a second click restarted the 24 hours; engine_safety.gov_keep_clock), and says so before pre() runs
    (pre() can fail for a moment, the dollars in a core chase between two orders, while the request goes on waiting: the page said "not
    done"); a missing approval says so (need_confirm), so the page shows its approval button.
    over (V0.11 S2C second fix round: the approval of a route, route_over): what this request is to the one that waits: 'same' (as above), 'clock' (this one's
    numbers replace it and its start time stays) or 'new' (it is replaced, and this one waits its own 24 hours). A replaced request is on the list of what was
    done, with the reason, and the event names it."""
    if check is not None and not check(): return dict(ok=False,error=err or 'צריך אישור',need_confirm=True)
    keep_=bool(ES('gov_keep_clock',True)); rt_=gov_route(kind) if ES('route_last_word',True) else None
    if rt_:          # V0.11 FINB (S2C-B2): it carries a route's approval too: with the numbers of now, stored in it and shown wherever it is (gov_route_limits)
        L_=route_limits(rt_,'main'); args=dict(args or {},route_limits=L_); he=f'{he} (אישור המסלול: {route_he(rt_,L_)})'
    if keep_:
        with GOV_LK: p0_=(_gov_load().get('pending') or {}).get(kind)
        if p0_ and (over is None or over(p0_)=='same'): return _gov_already((p0_.get('he') or he) if rt_ else he,kind,p0_)
    else: p0_=None
    if pre is not None and ES('gov_pre_check',True):
        e_=pre()
        if e_: return dict(ok=False,error=f'{he}: {e_}')
    fz_=freeze_why() if not (p0_ and over(p0_)=='clock') else None          # (smaller numbers in place of a request that waits lower what will come into force)
    if fz_:            # V0.11 S2D (X3 (b), enforce.slo_freeze): a spent error budget holds what raises risk, never an order
        override_note('*','slo_freeze' if EN('slo_freeze')=='on' else 'would_slo_freeze',dict(kind=kind,why=fz_[:3]),dict(ok=EN('slo_freeze')!='on'))
        if EN('slo_freeze')=='on': return dict(ok=False,code='slo_freeze',error=f'{he}: מוקפא עד שהתקלות יטופלו (דף הבקרה): '+'; '.join(fz_[:3]))
        SLOX.note('slo','freeze:'+str(kind),f'{he}: היה מוקפא (צל): '+'; '.join(fz_[:2]))
    h_=float(cfgv('governance','delay_h',24)); now=time.time(); s0_=dict(was=wait_was(kind,args)) if ES('route_last_word',True) else {}          # V0.11 last checks (S2E-E1): the state it was asked in (later_word)
    with GOV_LK:
        G_=_gov_load(); p_=G_['pending'].get(kind) if keep_ else None; w_=G_['pending'].get(kind) if over is not None else None; hw_=over(p_) if p_ and over is not None else 'same' if p_ else 'new'
        if hw_!='same':
            p_=None; n_=G_['pending'][kind]=dict(kind=kind,he=he,args=args,id=_secrets.token_hex(6),asked=round(now),at=round(now+h_*3600),asked_s=time.strftime('%Y-%m-%d %H:%M',time.gmtime(now)),at_s=time.strftime('%Y-%m-%d %H:%M',time.gmtime(now+h_*3600)),**s0_)
            if w_ and hw_=='clock': n_.update({q_:w_.get(q_) for q_ in ('asked','at','asked_s','at_s')})
            if w_: G_['done']=(G_.get('done') or [])[-49:]+[dict(w_,result='הוחלף',why=f"בקשה מאוחרת יותר באה במקומה: {he}, נכנסת לתוקף ב-{n_['at_s']} UTC",t=time.strftime('%Y-%m-%d %H:%M',time.gmtime(now)))]
            _gov_save(G_)
    if p_: return _gov_already((p_.get('he') or he) if rt_ else he,kind,p_)
    if w_:
        if _gov_acct(kind): _hv_reserve_sync(_gov_acct(kind))          # V0.11 last checks (S2E-E1): a smaller budget sets fewer dollars aside
        override_note('*','gov_replace',dict(kind=kind,dropped=PRV.money_text(str(w_.get('he') or '')),dropped_args=no_amounts(w_.get('args')),dropped_at=w_.get('at_s'),at=n_['at_s'],clock='kept' if hw_=='clock' else 'new'),dict(ok=True))
        dr_=f"{w_.get('he')} (הייתה נכנסת לתוקף ב-{w_.get('at_s')} UTC)"; k_c=hw_=='clock'
        tg(f"⏳ {he}: נכנס לתוקף ב-{n_['at_s']} UTC, במקום הבקשה שהמתינה: {dr_}. "+('אף מספר לא גדול יותר, ולכן השעון שלה נשמר' if k_c else f'השעון מתחיל מחדש ({h_:g} שעות)')+'. אפשר לבטל עד אז בדף בקרה.')
        return dict(ok=True,pending=True,kind=kind,at=n_['at_s'],asked=n_['asked_s'],dropped=dr_,clock_kept=k_c,note=f"{he}: נכנס לתוקף ב-{n_['at_s']} UTC, במקום הבקשה שהמתינה: {dr_}"+(', והשעון שלה נשמר' if k_c else '')+'. אפשר לבטל עד אז בדף בקרה.')
    override_note('*','gov_request',dict(kind=kind,at=n_['at_s']),dict(ok=True))
    if _gov_acct(kind): _hv_reserve_sync(_gov_acct(kind))
    tg(f"⏳ {he}: נכנס לתוקף ב-{n_['at_s']} UTC (עוד {h_:g} שעות). אפשר לבטל עד אז בדף בקרה.")
    return dict(ok=True,pending=True,kind=kind,at=n_['at_s'],asked=n_['asked_s'],**({'limits_he':route_he(rt_,L_)} if rt_ else {}),
                note=f'{he}: מגדיל סיכון, לכן נכנס לתוקף בעוד {h_:g} שעות ({n_["at_s"]} UTC). אפשר לבטל עד אז בדף בקרה.')
def gov_of(kind):
    """V0.10: the request of one kind as a page shows it: waiting (with its time) and the last result (applied, failed and why, cancelled)"""
    G_=_gov_load(); last_=next((d_ for d_ in reversed(G_.get('done') or []) if d_.get('kind')==kind),None)
    # V0.11: pre_check: the /live page makes its own "set a budget first" check only while the server's (engine_safety.gov_pre_check) is on
    # (engine_safety.gov_page_pre_check; off = V0.10: the page always checks)
    return dict(on=gov_delay_on(),delay_h=float(cfgv('governance','delay_h',24)),pending=G_['pending'].get(kind),pre_check=bool(ES('gov_pre_check',True)) or not ES('gov_page_pre_check',True),
                last=last_ and {k_:last_.get(k_) for k_ in ('kind','he','asked_s','at_s','result','error','why','t','tries')})
def gov_cancel(kind,why,sync=True):
    """sync: the dollars set aside for a harvest request are given back now, in the request's own account only (V0.10: no other account's
    lock is taken, so two emergency sales at the same moment, each holding its own account's lock, no longer wait for each other);
    sync=False: at the next minute (gov_tick) (halt_all: no account's lock is waited for before the halts)"""
    with GOV_LK:
        G_=_gov_load(); p_=G_['pending'].pop(kind,None)
        if p_: G_['done']=(G_.get('done') or [])[-49:]+[dict(p_,result='בוטל',why=why,t=time.strftime('%Y-%m-%d %H:%M',time.gmtime()))]; _gov_save(G_)
    if p_:
        if getattr(LWT,'ended',None) is not None: LWT.ended.append((str(kind),f"{p_.get('he')} (הייתה נכנסת לתוקף ב-{p_.get('at_s')} UTC)"))          # V0.11 last checks (S2E-E1): the click that runs now says so (word_note)
        override_note('*','gov_cancel',dict(kind=kind,why=why),dict(ok=True))
        tg(f"✖️ {p_.get('he')}: בוטל ({why})")
        if sync and _gov_acct(kind): _hv_reserve_sync(_gov_acct(kind))
    return dict(ok=True,cancelled=bool(p_))
def _hv_reserve_sync(only=None,wait=None):
    """V0.10: the budget of a request to turn the harvest to real money is set aside in its account while the request waits (LiveBot.hv_reserve:
    the core does not plan with it, the other sleeves do not spend it), and given back when it applies, is cancelled or fails. Until V0.09 the
    core spent those dollars a minute after the request, and it failed 24 hours later ("bigger than the free dollars"). Called on every
    request and cancel (only: that request's account) and every minute (gov_tick: every account, one lock at a time), so the accounts follow
    governance.json.
    V0.11 (S0-27, engine_safety.ops_isolated): wait = seconds the minute tick waits for an account's lock when its reserve does change (a step
    holding it through CEX.IO calls); past that the account is synced the next minute. None (a request, a cancel; the switch off): as V0.10."""
    P_=_gov_load().get('pending') or {}
    for n_,b_ in list(ACCTS.items()):
        if b_ is None or (only is not None and n_!=only): continue
        p_=P_.get('harvest_real:'+n_)
        try: on_=bool(p_); bud_=(p_.get('args') or {}).get('budget') if p_ else None
        except Exception as e_: log('harvest reserve',n_,repr(e_)[:200]); continue      # a request of the wrong shape: logged, the next account (as V0.10)
        try: b_.gov_hint=(float(b_.clock()),{'harvest_real':True} if on_ else {})      # V0.11 F4 fix round (FB-20): a reserve no waiting request asks for has no owner
        except Exception: pass
        lk_=getattr(b_,'lock',None) if wait is not None else None
        if lk_ is not None:
            try: same_=bool(b_.safe('hv_reserve_nolock',True)) and bool(b_._hv_reserve_same(on_,bud_))      # nothing changes: no lock (V0.11 B0)
            except Exception: same_=False
            if same_: lk_=None
            elif not lk_.acquire(timeout=wait): log('harvest reserve',n_,'executor busy: next minute'); continue
        try: b_.hv_set_reserve(on_,bud_)
        except Exception as e_: log('harvest reserve',n_,repr(e_)[:200])
        finally:
            if lk_ is not None: lk_.release()
def _gov_same(k_,p_):
    """V0.10: the request p_ of kind k_ is still the one that waits (not cancelled, not replaced by a new request) in governance.json"""
    c_=(_gov_load().get('pending') or {}).get(k_); return _gov_is(c_,p_)
def _gov_is(c_,p_):
    """V0.10: c_ (waiting now) is the request p_: the same time asked and the same id (a request cancelled and asked again in the same
    second is another request; a record written before V0.10 has no id)"""
    return bool(c_) and c_.get('asked')==p_.get('asked') and c_.get('id')==p_.get('id')
def _gov_close(G_,k_,c_,ok_,err_,code_,t_):
    """V0.10: a due request leaves the waiting list with its result (applied, or failed with the tries when it was tried again)"""
    G_['pending'].pop(k_,None)
    if not ok_ and c_.get('tries'): err_=f"{err_} (נוסה שוב כל דקה במשך {max(round((t_-float(c_.get('retry_since') or t_))/60),1)} דקות, {int(c_['tries'])+1} ניסיונות)"
    G_['done']=(G_.get('done') or [])[-49:]+[dict(c_,result='הופעל' if ok_ else 'נכשל',error=None if ok_ else err_,code=code_,t=time.strftime('%Y-%m-%d %H:%M',time.gmtime(t_)))]
    return err_
def _gov_harvest_apply(k_,p_):
    a_=p_.get('args') or {}
    if ES('gov_own_acct',True):
        # V0.10: applied only in the request's own account (the kind names it). V0.09 fell back to the main account when that account was gone:
        # a request made for an account that was then turned off and removed turned the MAIN account's harvest to real money, with the click
        # given for the other account (engine_safety.gov_own_acct; off = V0.09)
        n_=_gov_acct(k_) or str(a_.get('acct') or 'main')
        b_=ACCTS.get(n_) or (LVB if n_=='main' else None)
        if not b_ or (a_.get('acct') and str(a_.get('acct'))!=n_):
            return dict(ok=False,code='no_account',error=f'החשבון "{n_}" כבר לא קיים בבוט (הוסר?), ולכן הקציר לא עבר לכסף אמיתי באף חשבון')
    else: b_=ACCTS.get(a_.get('acct') or 'main') or LVB
    if not b_: return dict(ok=False,code='no_account',error='אין חשבון')
    lk_=getattr(b_,'lock',None) if ES('gov_apply_lock',True) else None
    with (lk_ if lk_ is not None else _NoLock()):
        # V0.10: under the account's lock: the emergency sale ends a waiting request inside its own lock (liquidate's before), so a request
        # it ended is not applied after the sale; and the halt is read where no step can add one in between (engine_safety.gov_apply_lock)
        if lk_ is not None and not _gov_same(k_,p_): return dict(ok=False,code='gone',error='הבקשה בוטלה בינתיים')
        if ES('gov_stop_ends',True):
            hh_=b_._hard()
            # V0.10: not while the account's trading is stopped (the emergency sale, "turn off all real money", a halt for safety): until V0.09
            # the harvest turned to real money under the halt, and its money came back after the sale had turned it off. Not tried again.
            if hh_: return dict(ok=False,code='halt',error='המסחר בחשבון עצור ('+'; '.join(str(h_.get('reason') or h_.get('kind'))[:80] for h_ in hh_)+'), ולכן הקציר לא עבר לכסף אמיתי. אחרי "המשך" אפשר לבקש שוב.')
        snap_=b_.hv_snapshot() if lk_ is not None else None
        # V0.11 stage 2 (S2E): the owner's own approved request: it also brings back a harvest he had moved to shadow
        kw_=dict(mode='real',budget=a_.get('budget'),confirm=CNSN.CLICK,max_loss_pct=a_.get('max_loss_pct'),depth=a_.get('depth')); r_=b_.hv_owner_real(**kw_) if hasattr(b_,'hv_owner_real') else b_.set_harvest(**kw_)
        if lk_ is None or not (r_ or {}).get('ok'): return r_
        # V0.10: applied and recorded as one step. Still under the account's lock (no step has run, no order was sent), the request leaves the
        # waiting list, under the governance lock, only if it is still the one that waits. A cancel or "turn off all real money" made during the
        # attempt (gov_cancel takes no account lock) is honoured: the harvest goes back to how it was, so the cancel's answer ("cancelled") is
        # true; a cancel made after this finds nothing waiting and says so (cancelled: false)
        with GOV_LK:
            G_=_gov_load(); c_=(G_.get('pending') or {}).get(k_)
            if _gov_is(c_,p_):
                _gov_close(G_,k_,c_,True,None,r_.get('code'),time.time()); _gov_save(G_); return dict(r_,recorded=True)
        b_.hv_restore(snap_,'קציר טווח: הבקשה להפעיל בכסף אמיתי בוטלה בזמן ההפעלה, ולכן הקציר חזר למצבו הקודם (לא נשלחה אף פקודה)')
        return dict(ok=False,code='gone',undone=True,error='הבקשה בוטלה בזמן ההפעלה; הקציר חזר למצבו הקודם')
class _NoLock:
    def __enter__(self): return self
    def __exit__(self,*a): return False
def _gov_ai_apply(k_,p_):
    """V0.11 (engine_safety.gov_ai_atomic; off = V0.10): a due request to give the AI brain authority is applied and recorded in one step,
    under the governance lock (set_authority writes only the brain's own file: no account lock, no network, so a cancel waits microseconds).
    A cancel from another thread either comes first (nothing is applied: 'gone') or finds nothing waiting (cancelled: false). One made from
    inside the apply finds the lock open (it is reentrant), so the request is read again after the apply and, when it is gone, the authority
    goes back to how it was. V0.10 applied it outside any lock: a cancel during the apply answered "cancelled" while the authority was turned
    on anyway, and Telegram then told the user to move the harvest.
    And when set_authority itself raises (its save of the brain's file failed after it had turned the authority on in memory, which is what
    real_target reads), the authority goes back to how it was before the error goes on: the minute records the request as failed and Telegram
    says "not applied", so the authority is not left on (V0.10 left it on in memory until the next restart)."""
    with GOV_LK:
        if not _gov_same(k_,p_): return dict(ok=False,code='gone',error='הבקשה בוטלה בינתיים')
        was_=dict(AIB.st.get('authority') or dict(on=False,at=None))
        try: r_=AIB.set_authority(True,CNSN.CLICK,((LOOP.st.get('verdicts') or {}).get('ai') or {}).get('verdict')) or {}
        except Exception:
            _gov_ai_undo(was_); raise          # set_authority's own save failed: not applied, so not left on in memory either
        if not r_.get('ok'): return r_
        try:
            G_=_gov_load(); c1_=(G_.get('pending') or {}).get(k_)
            if _gov_is(c1_,p_): _gov_close(G_,k_,c1_,True,None,r_.get('code'),time.time()); _gov_save(G_); return dict(r_,recorded=True)
        except Exception:
            _gov_ai_undo(was_); raise          # not recorded as applied: the authority is not left on
        _gov_ai_undo(was_)
        return dict(ok=False,code='gone',undone=True,error='הבקשה בוטלה בזמן ההפעלה; הסמכות של מוח AI חזרה למצבה הקודם')
def _gov_ai_undo(was_):
    """V0.11: the AI brain's authority back to was_ (the request was cancelled during its apply, or could not be recorded, or set_authority's
    own save failed). Memory first (real_target reads it); a save that fails too is logged and does not hide the first error: the brain's
    file follows memory at its next save (step_plans saves every hour)."""
    with AIB.lock:
        AIB.st['authority']=dict(was_)
        try: AIB.save()
        except Exception as e_: log('governance','ai authority undo: save failed',repr(e_)[:160])
    log('governance','ai authority back to',bool(was_.get('on')))
def gov_tick():
    """apply the delayed changes that came due (called every minute).
    V0.10: a due request to turn the harvest to real money that fails for a reason that can clear by itself (the answer's code in
    LV.HV_CLEARS, or an error) stays waiting, with its dollars set aside, and is tried again every minute for governance.retry_min minutes
    from its first attempt (0 = V0.09: one attempt); the pages say it is retrying and why; then it fails with the last reason. Until V0.09 a
    core chase between two orders at that minute refused it, and the user had to ask again and wait another 24 hours. Each request is
    applied outside the governance lock and written back only while it is still the one that waits, so a cancel made during the attempt
    stands (V0.09's save at the end of the minute could bring back a request cancelled meanwhile)."""
    now=time.time()
    try: exp_waits_end()
    except Exception as e_: log('governance','experiment waits',repr(e_)[:160])
    try: restored_waits_end()
    except Exception as e_: log('governance','restored waits',repr(e_)[:160])
    with GOV_LK: all_=[(k_,dict(p_)) for k_,p_ in _gov_load()['pending'].items()]
    due_=[(k_,p_) for k_,p_ in all_ if now>=float(p_.get('at') or 0) or gov_eased(k_,p_)]          # V0.11 stage 2 (S2E second fix round, S2E-R3): an approved raise that lowers now is done at once
    rm_=gov_retry_min()
    for k_,p_ in due_:
        a_=p_.get('args') or {}; r_=dict(ok=False,error='לא מוכר')
        if (w_:=later_word(k_,p_)): gov_cancel(k_,w_); continue          # V0.11 last checks (S2E-E1): he lowered the same thing after he asked: it ends, and he is told
        try:
            LWT.due=(k_,p_)
            # V0.11: the AI authority applied and recorded in one step (_gov_ai_apply; engine_safety.gov_ai_atomic, off = V0.10)
            # V0.11 (B6 fix round): the AI's authority approved on the authority's card is checked again as the authority's other proposals (AUTH.apply)
            if k_=='ai_authority' and _gov_by_auth(p_) and not _auth_live(): r_=dict(ok=False,code='authority',error='הסמכות כבויה או קפואה, ולכן הסמכות של מוח AI שאישרת בכרטיס שלה לא הופעלה')
            elif k_=='ai_authority': r_=_gov_ai_apply(k_,p_) if ES('gov_ai_atomic',True) else AIB.set_authority(True,CNSN.CLICK,((LOOP.st.get('verdicts') or {}).get('ai') or {}).get('verdict'))
            elif k_.startswith('harvest_real:'): r_=_gov_harvest_apply(k_,p_)
            elif k_.startswith('authority:'): r_=authority_apply(k_.split(':',1)[1],a_)      # V0.11 (S0-21): an approved proposal of the authority
            elif k_=='ai_off': r_=ai_off_apply(p_.get('args'))          # V0.11 stage 2 (S2E fix round): the end of the AI's authority that would raise the core's exposure
            elif k_=='one_real': r_=_gov_one_apply(k_,p_)      # V0.11 (RISK-1): the user's approval of the one decision's steps above V7
            elif k_.startswith('safety:'): r_=_gov_safety_apply(k_,p_)      # V0.11 stage 1 (MB1A, enforce.switch_gov): a safety switch turned off after the delay
            elif k_.startswith('rules:'): r_=_gov_rules_apply(k_,p_)        # V0.11 stage 1 (P58): a change of the rules page that waited 24 hours
            elif k_.startswith('risk:'): r_=_gov_risk_apply(k_,p_)          # V0.11 stage 1 (MB1A fix round, enforce.switch_gov on): a cap of the live page widened after the delay
            elif k_.startswith('loss_stop:'): r_=_gov_loss_stop_apply(k_,p_)      # V0.11 F4 fix round (FB-16): leaving the loss stop's enforcement
            elif k_.startswith('sleeve:'): r_=_gov_sleeve_apply(k_,p_)            # V0.11 stage 2 (S2C, T1): a stopped sleeve started again after the delay
            elif k_.startswith('route:'): r_=_gov_route_apply(k_,p_)              # V0.11 stage 2 (S2C, M9): a real-money route approved after the delay
            elif k_=='glide:plan': r_=glide_store((p_.get('args') or {}).get('monthly_deposit'),via='governance')          # V0.11 stage 2 (S2F, D1.4): a higher deposit plan while the glide is on
            elif k_.startswith('exec_wait:'): r_=_gov_exec_wait_apply(k_,p_)      # V0.11 FINB (OWN-1): a longer wait of a limit, proposed by the execution study
            elif k_.startswith(('module:','hv_release:','loop:','raise:')): r_=_gov_module_apply(k_,p_)          # V0.11 stage 2 (S2E): the modules, the harvest's money, the promotions
        except Exception as e_: r_=dict(ok=False,code='error',error=repr(e_)[:160])
        finally: LWT.due=None
        if k_=='ai_authority' and (r_ or {}).get('ok') and _gov_by_auth(p_):
            try: AUTH.ai_approved()            # V0.11 (B6 fix round): it belongs to the authority (turning the authority off turns it off)
            except Exception as e_: log('governance','ai by authority',repr(e_)[:160])
        r_=r_ or {}; ok_=bool(r_.get('ok')); t_=time.time()
        if ok_: route_gov_approval(k_,p_)          # V0.11 stage 2 (S2C, M9): the owner's request that turned a real-money route on is its approval, with its expiry
        if ok_ and r_.get('recorded'):          # V0.10: applied and recorded in one step under the account's lock (_gov_harvest_apply)
            tg(f"✅ {p_.get('he')}: נכנס לתוקף"); continue
        again_=(not ok_ and rm_>0 and k_.startswith('harvest_real:') and (r_.get('code') in LV.HV_CLEARS or r_.get('code')=='error'))
        tries_=None; gone_=False; err_=r_.get('error')
        with GOV_LK:
            G_=_gov_load(); c_=G_['pending'].get(k_)
            if not _gov_is(c_,p_): gone_=True          # cancelled while it was tried: the cancel stands
            else:
                first_=float(c_.get('retry_since') or t_); until_=first_+rm_*60
                if again_ and t_<until_:
                    tries_=int(c_.get('tries') or 0)+1
                    c_.update(retry_since=round(first_),retry_until=round(until_),until_s=time.strftime('%Y-%m-%d %H:%M',time.gmtime(until_)),tries=tries_,
                              last_error=str(err_)[:400],last_code=r_.get('code'),last_try_s=time.strftime('%Y-%m-%d %H:%M',time.gmtime(t_)))
                else: err_=_gov_close(G_,k_,c_,ok_,err_,r_.get('code'),t_)
                _gov_save(G_)
        if gone_:
            if ok_ and k_.startswith('route:'): tg(f"⚠️ {p_.get('he')}: נכנס לתוקף באותו רגע שבו הבקשה בוטלה או הוחלפה. אם לא רצית אותו: בטל את האישור של המסלול בדף הבקרה.")
            elif ok_: tg(f"⚠️ {p_.get('he')}: הופעל בזמן שהבקשה בוטלה. אם לא רצית אותו: העבר את הקציר למצב אחר בדף \"חשבון אמיתי\".")
            continue
        if tries_ is not None:
            if tries_==1: tg(f"⏳ {p_.get('he')}: הגיע הזמן, אבל עוד לא הופעל ({err_}). הבוט מנסה שוב כל דקה עד {time.strftime('%H:%M',time.gmtime(until_))} UTC, והדולרים נשארים שמורים לו.")
            continue
        tg(f"{'✅' if ok_ else '⚠️'} {p_.get('he')}: {'נכנס לתוקף' if ok_ else 'לא הופעל: '+str(err_)}")
    _hv_reserve_sync(wait=5. if ES('ops_isolated',True) else None)        # V0.11 (S0-27): a busy executor is synced the next minute
    return [k_ for k_,_ in due_]
def capital_view():
    """V0.06 (the research: deposits are the main growth lever; the cliff): the real account's value against the cliff (about $52, where a
    25-point step of V7 is under the exchange minimum) and the comfortable level ($130: a 10% step is $13), the months to it at
    monthly_deposit, the deposits so far, and the time-weighted return (deposits not counted as profit). V0.11 last checks (THIRD-T6): equity is None,
    with the reason in why, when there is no account or its balance or price was not read yet (it was 0.0, or the dollars alone); mode says whose value
    it is: live (real money), paper or off"""
    b_=ACCTS.get('main') or LVB; no_=lambda why_,**k_: dict(dict(ok=False,equity=None,mode=None,why=why_,text=why_),**k_)
    if not b_: return no_('אין חשבון אמיתי')
    try:
        md_={'live':'live','shadow':'paper'}.get(b_.st.get('mode'),'off')
        q_=b_.last_quote or {}; bal_=b_.last_bal or {}; px_=float(q_.get('mid') or 0)
        if any((bal_.get(c_) or {}).get('total') is None for c_ in ('USD','BTC')): return no_('השווי לא ידוע: היתרה עוד לא נקראה מהבורסה',mode=md_)
        if px_<=0: return no_('השווי לא ידוע: אין עדיין מחיר מהבורסה',mode=md_)
        eq_=float((bal_.get('USD') or {}).get('total') or 0)+float((bal_.get('BTC') or {}).get('total') or 0)*px_
        cliff_=52.; good_=130.; dep_=float(conf.get('monthly_deposit') or 0)
        flows_=[f_ for f_ in (b_.st.get('flows') or []) if isinstance(f_,dict)]; dsum_=round(sum(float(f_.get('usd') or 0) for f_ in flows_),2)
        twr_=None
        try: twr_=round((float(b_.perf_ratio(eq_))-1)*100,2) if eq_ else None
        except Exception: pass
        mo_=None if eq_>=good_ else (round((good_-eq_)/dep_,1) if dep_>0 else None)
        t_=(f"שווי{' על הנייר' if md_=='paper' else ''} {eq_:.2f}$. הצוק: כ-{cliff_:.0f}$ (מתחתיו הליבה לא יכולה לעקוב אחרי צעד של V7). רמה נוחה: {good_:.0f}$ (צעד של 10% = 13$). "
            +(f"בהפקדה של {dep_:g}$ בחודש: עוד כ-{mo_} חודשים." if mo_ is not None else ('מעל הרמה הנוחה.' if eq_>=good_ else 'לא הוגדרה הפקדה חודשית (monthly_deposit).'))
            +(f" הפקדות ומשיכות עד עכשיו: {dsum_:+.2f}$." if flows_ else '')+(f" תשואה משוקללת בזמן (בלי ההפקדות): {twr_:+.2f}%." if twr_ is not None else ''))
        return dict(ok=True,equity=round(eq_,2),mode=md_,cliff=cliff_,good=good_,monthly_deposit=dep_,months_to_good=mo_,deposits=dsum_,twr_pct=twr_,text=t_)
    except Exception as e_: return no_('לא חושב: '+type(e_).__name__)
def safety_switches_view():
    """V0.06: every safety switch, its default and its value now (the executor's cfg.safety and the engine's V0.06 switches)"""
    b_=ACCTS.get('main') or LVB; rows=[]
    if b_:
        ss_=(b_.st.get('safety_set') or {})
        for k_,d_ in sorted(LB_DEF_SAFETY().items()): rows.append(dict(scope='live',key=k_,default=d_,now=b_.safe(k_,d_),set=ss_.get(k_),v006=False))
        for k_,(d_,he_) in LV.V006_SAFE.items(): rows.append(dict(scope='live',key=k_,default=d_,now=b_.safe(k_,d_),set=ss_.get(k_),he=he_,v006=True))
    try: es_=json.load(open(f'{HOME}/state/engine_safety_set.json',encoding='utf-8'))
    except Exception: es_={}
    for k_,he_ in ENGINE_V006.items(): rows.append(dict(scope='engine',key=k_,default=True,now=bool(ES(k_,True)),set=es_.get(k_),he=he_,v006=True))
    # V0.11 stage 1 (MB1A fix round, enforce.registry on): a switch whose ON raises risk (swing_real, expect_lift, hv_release_gate) needs a reason to be
    # turned on too: each row says so (reason_on), so the control page asks for it before it sends (the first round refused every such click)
    reg_=EN('registry')
    for r_ in rows:
        try: e_=POL.spec(('engine_safety.' if r_['scope']=='engine' else 'live.safety.')+r_['key']) or {}
        except Exception: e_={}
        r_['risk']=e_.get('risk'); r_['reason_on']=bool(reg_=='on' and e_.get('type')=='bool' and e_.get('risk')=='on')
    on_=[r_['key'] for r_ in rows if r_.get('reason_on')]
    return dict(ok=True,rows=rows,changed=[r_ for r_ in rows if r_['now']!=r_['default']],
                note='כיבוי מתג בטיחות דורש סיבה ונרשם ביומן העקיפות; הדלקה חלה מיד'+(f" (מלבד {', '.join(on_)}: ההדלקה שלהם מגדילה סיכון ולכן דורשת סיבה)" if on_ else '')+'.')
def LB_DEF_SAFETY(): return dict(LV.DEF.get('safety') or {})
def _switch_now(sc_,k_,acct_):
    """V0.11 stage 1 (MB1A): a switch's value now, by its scope (live: the account's; engine: engine_safety; enforce: the enforce section)"""
    if sc_=='enforce': return EN(k_)
    e_=POL.spec(('engine_safety.' if sc_=='engine' else 'live.safety.')+k_) or {}
    if sc_=='engine': return ES(k_,e_.get('default',True))
    b_=ACCTS.get(acct_) or LVB
    return b_.safe(k_,(LV.DEF.get('safety') or {}).get(k_,LV.V006_SAFE.get(k_,(e_.get('default'),))[0])) if b_ else e_.get('default')
def switch_money_he(k_,new_):
    """V0.11 stage 2 (S2E fix round): what a request to take enforce.hv_move_cash away from 'on' is about, in dollars of every account ('' for any other change)"""
    if k_!='hv_move_cash' or EN(k_)!='on' or new_=='on': return ''
    h_=u_=0.
    for b_ in list(ACCTS.values()):
        if not hasattr(b_,'modules_view'): continue
        try:
            px_=float((b_.last_quote or {}).get('mid') or 0.); v_=b_.hv_value(px_) if (b_.st.get('harvest') or {}).get('real') else 0.
            if (b_.st.get('harvest') or {}).get('mode')=='real': u_+=v_
            elif b_._hv_keep(): h_+=v_
        except Exception as e_: log('switch money',repr(e_)[:160])
    return f' · {h_:.2f}$ של הקציר ששמורים בצד עכשיו נשארים שמורים עד שתאשר שחרור. מעכשיו מה שהקציר יחזיק כשייצא מכסף אמיתי ({u_:.2f}$ עכשיו) יעבור לליבה לבד'
def _switch_gov(sc_,k_,v_,why_,acct_):
    """V0.11 stage 1 (MB1A, M1, enforce.switch_gov): turning a safety switch off, or widening a limit, from the page waits governance.delay_h
    hours (cancellable on the control page, as every change that raises risk); turning one on or tightening applies at once. 'shadow' (the
    default): it applies at once, as stage 0, and the request it would have made is journaled (would_wait). 'off' = stage 0. None = go on."""
    m_=EN('switch_gov')
    fw_={'engine':'engine_safety.','enforce':'enforce.'}.get(sc_,'live.safety.')+k_
    if POL.always_waits(fw_) and gov_delay_on():
        # V0.11 stage 2 (S2E): a mode whose 'on' leaves more real money at risk always waits, whatever enforce.switch_gov says (S2F second fix round:
        # and leaving live.safety.expect_perf_base 'on', per account)
        r0_=POL.validate(fw_,v_); was_=_switch_now(sc_,k_,acct_)
        if r0_['ok'] and POL.loosens(fw_,was_,r0_['value']):
            if len(why_)<4: return dict(ok=False,error='שינוי שמגדיל סיכון דורש סיבה (לפחות כמה מילים)',need_reason=True)
            return gov_request(f'safety:{sc_}:{acct_}:{k_}',f'{k_}: {was_} → {r0_["value"]}'+(f' (חשבון {acct_})' if sc_=='live' else '')+(switch_money_he(k_,r0_['value']) if sc_=='enforce' else ''),dict(scope=sc_,acct=acct_,key=k_,value=r0_['value'],reason=why_[:200]))
    if m_=='off' or len(why_)<4: return None                       # no reason: the setter itself refuses it
    if sc_=='live' and k_=='loss_stop': return None                # V0.11 F4 fix round: its own route (loss_stop_route); the setter refuses it here
    full_={'engine':'engine_safety.','enforce':'enforce.'}.get(sc_,'live.safety.')+k_
    try:
        r0_=POL.validate(full_,v_)
        if not r0_['ok']: return None                                # an invalid value: the setter refuses it
        cur_=_switch_now(sc_,k_,acct_)
        if not POL.loosens(full_,cur_,r0_['value']): return None        # only a change that raises risk waits (turning swing_real off applies at once)
    except Exception: return None
    if m_=='shadow' or not gov_delay_on():
        if m_=='shadow' and ALG.on(conf.get('enforce')): ALG.append(HOME,'would_wait',dict(what='switch_gov',scope=sc_,acct=acct_,key=k_,value=r0_['value'],was=cur_,delay_h=float(cfgv('governance','delay_h',24))),fsync=True)
        return None
    he_=f'מתג בטיחות {k_} ({ {"engine":"מנוע","enforce":"אכיפה"}.get(sc_,"חשבון "+acct_) }): {cur_} → {r0_["value"]}'
    return gov_request(f'safety:{sc_}:{acct_}:{k_}',he_,dict(scope=sc_,acct=acct_,key=k_,value=r0_['value'],reason=why_[:200]))
def loss_stop_route(bot,b,reset=False):
    """V0.11 F4 fix round (FB-16, sections 0.1-5 and 0.2): the control page's loss-stop row. 'on' (lowers risk) applies at once with the click;
    leaving 'on' (back to shadow or off) and a reset while it enforces and is breached let the sleeves in again: they need the click and (to
    leave 'on') a written reason, and they go through the governance wait of enforce.switch_gov: 'on' = a request that applies after
    governance.delay_h hours (cancellable in the table of changes that raise risk), 'shadow' (the default) = at once, with the request it
    would have made journaled (would_wait), 'off' = at once (F4 as merged). The request, when due, is applied by the same setter."""
    acct_=str(getattr(bot,'name','main') or 'main'); why_=str(b.get('reason') or '').strip(); m_=str(b.get('mode') or '').lower()
    on_=bot._ls_mode()=='on'
    if reset: up_=on_ and bool((bot.st.get('loss_stop') or {}).get('breached'))
    else: up_=on_ and m_ in ('off','shadow')
    if not up_ and not reset and m_=='on':          # V0.11 last checks (S2E-E1): turning it on ends a waiting request to leave it or to reset it
        r_=bot.set_loss_stop(m_,confirm=b.get('confirm'),reason=why_)
        if (r_ or {}).get('ok'): last_word(acct_,act='loss_stop_on')
        return r_
    if not up_: return bot.loss_stop_reset(confirm=b.get('confirm')) if reset else bot.set_loss_stop(m_,confirm=b.get('confirm'),reason=why_)
    if not CNSN.ok('loss_stop',b.get('confirm')): return dict(ok=False,error=CNSN.err('loss_stop'),need_confirm=True)
    if not reset and len(why_)<4: return dict(ok=False,error='יציאה מאכיפת עצירת ההפסד דורשת סיבה (לפחות כמה מילים)',need_reason=True)
    g_=EN('switch_gov'); op_='reset' if reset else m_
    if g_=='on' and gov_delay_on():
        he_=f"עצירת ההפסד בחשבון {acct_}: "+('איפוס המדידה (השרוולים נכנסים שוב)' if reset else f"מאכיפה ל-{ {'shadow':'צל','off':'כבוי'}[m_] } (השרוולים נכנסים שוב)")
        r_=gov_request(f"loss_stop:{acct_}:{'reset' if reset else 'mode'}",he_,dict(acct=acct_,op=op_,reason=why_[:200]))
        override_note(acct_,'loss_stop_gov',dict(op=op_,reason=why_[:200]),r_); return r_
    if g_=='shadow' and ALG.on(conf.get('enforce')):
        ALG.append(HOME,'would_wait',dict(what='loss_stop',acct=acct_,op=op_,delay_h=float(cfgv('governance','delay_h',24))),fsync=True)
    return bot.loss_stop_reset(confirm=b.get('confirm')) if reset else bot.set_loss_stop(m_,confirm=b.get('confirm'),reason=why_)
def _gov_loss_stop_apply(k_,p_):
    """V0.11 F4 fix round (FB-16): a due request to leave the loss stop's enforcement or to reset it while it enforces, applied by its setter
    (the click was given with the request)"""
    a_=p_.get('args') or {}; b_=ACCTS.get(str(a_.get('acct') or 'main')) or (LVB if str(a_.get('acct') or 'main')=='main' else None)
    if b_ is None: return dict(ok=False,error='אין חשבון')
    if a_.get('op')=='reset': return b_.loss_stop_reset(confirm=CNSN.CLICK)
    return b_.set_loss_stop(str(a_.get('op') or 'shadow'),confirm=CNSN.CLICK,reason=str(a_.get('reason') or 'בקשה שהמתינה 24 שעות'))
def _gov_safety_apply(k_,p_):
    """V0.11 stage 1 (MB1A): a due request to turn a safety switch off or widen a limit (enforce.switch_gov on), applied by the same setter"""
    a_=p_.get('args') or {}
    return safety_switch_set(dict(scope=a_.get('scope'),acct=a_.get('acct'),key=a_.get('key'),value=a_.get('value'),reason=a_.get('reason') or 'בקשה שהמתינה 24 שעות'),_gov=True)
def _enforce_set(k_,v_,why_):
    """V0.11 stage 1 (MB1A): one key of the enforce section from the page: always checked against its declaration (the section is new: no
    stage-0 behaviour to keep); lowering a mechanism needs a reason; kept in state/enforce_set.json and given to every account at once"""
    if k_ not in POL.ENFORCE: return dict(ok=False,error='מתג לא מוכר')
    r0_=POL.validate('enforce.'+k_,v_)
    if not r0_['ok']: return dict(ok=False,code=r0_['code'],error=r0_['error'])
    v_=r0_['value']; cur_=EN(k_); aud_=ALG.on(conf.get('enforce'))
    if POL.loosens('enforce.'+k_,cur_,v_) and len(why_)<4: return dict(ok=False,error='הורדה של מנגנון אכיפה דורשת סיבה (לפחות כמה מילים)')
    if k_=='glide' and v_=='on' and cur_!='on':          # V0.11 stage 2 (S2F, D1.4): never on without the owner's own plan; from here the page's number alone rules
        s0_=glide_plan_state()
        if s0_['v'] is None: return dict(ok=False,code='no_plan',error='חוגת הגלישה נשענת על תוכנית ההפקדות שלך: קבע אותה קודם בדף סיכון, בכרטיס "חוגת גלישה" (0 = בלי הפקדות)'+('' if s0_['why']=='no_plan' else f". עכשיו: {GLC.STUCK[s0_['why']]}"))
        r0_=dict(ok=True) if s0_['file'] else glide_store(s0_['v'])
        if not r0_.get('ok'): return r0_
    p_=f'{HOME}/state/enforce_set.json'
    try: S_=json.load(open(p_,encoding='utf-8'))
    except Exception: S_={}
    S_[k_]=dict(v=v_,was=cur_,reason=why_[:200],t=time.strftime('%Y-%m-%d %H:%M',time.gmtime())); wjson(p_,S_); conf.setdefault('enforce',{})[k_]=v_
    if k_=='hygiene': TRLM.set_hygiene(v_)          # V0.11 (MB1B, X2): the research runs follow the page at once
    for b_ in list(ACCTS.values()):
        try: b_.cfg['enforce']=dict(conf.get('enforce') or {})
        except Exception: pass
    if aud_: ALG.approve_part(HOME,'engine',eng_part(),'enforce',route='engine',limits={k_:v_,'was':cur_,'reason':why_[:120]},by='user',via='page')
    return dict(ok=True,key=k_,value=v_,was=cur_)
def safety_switch_set(b,_gov=False):
    sc_=str(b.get('scope') or 'live'); k_=str(b.get('key') or ''); v_=b.get('value'); why_=str(b.get('reason') or '').strip(); reg_=EN('registry')
    if not _gov:
        g_=_switch_gov(sc_,k_,v_,why_,str(b.get('acct') or 'main'))
        if g_ is not None:
            override_note(str(b.get('acct') or 'main'),'safety_switch_gov',dict(scope=sc_,key=k_,value=v_,reason=why_[:200]),g_); return g_
    if sc_=='enforce':
        r_=_enforce_set(k_,v_,why_)
    elif sc_=='engine':
        # V0.11 stage 1 (MB1A, M1, enforce.registry): the engine's switches read with ES() that ENGINE_V006 did not list are declared too; a value
        # is checked against its type and range (stage 0 took bool() of anything: the text 'false' turned a switch on)
        ek_=set(ENGINE_V006)|({k_[len('engine_safety.'):] for k_ in POL.registry('engine')} if reg_=='on' else set())
        if reg_=='shadow' and k_ not in ek_ and POL.spec('engine_safety.'+k_) is not None and ALG.on(conf.get('enforce')):
            ALG.append(HOME,'registry',dict(op='would_accept',scope='engine',key=k_,value=str(v_)[:40]))      # MB1A fix round: shadow records only (stage 0: unknown)
        if k_ not in ek_: return dict(ok=False,error='מתג לא מוכר')
        e_=POL.spec('engine_safety.'+k_) or {}; bool_=e_.get('type','bool')=='bool'
        if reg_!='off':
            r0_=POL.validate('engine_safety.'+k_,v_)
            if not r0_['ok']:
                if ALG.on(conf.get('enforce')): ALG.append(HOME,'registry',dict(op='refused' if reg_=='on' else 'would_refuse',scope='engine',key=k_,value=str(v_)[:40],code=r0_['code']))
                if reg_=='on': return dict(ok=False,code=r0_['code'],error=r0_['error'])
            elif reg_=='on': v_=r0_['value']
        if bool_: v_=bool(v_); cur_=bool(ES(k_,True))
        else: cur_=ES(k_,e_.get('default'))
        if cur_ is True and v_ is False and len(why_)<4: return dict(ok=False,error='כיבוי מתג בטיחות דורש סיבה')
        if reg_=='on' and POL.loosens('engine_safety.'+k_,cur_,v_) and len(why_)<4: return LV.LiveBot._need_reason(k_,cur_,v_)      # MB1A fix round: worded for a switch or a limit, need_reason for the page
        p_=f'{HOME}/state/engine_safety_set.json'
        try: S_=json.load(open(p_,encoding='utf-8'))
        except Exception: S_={}
        S_[k_]=dict(v=v_,was=cur_,reason=why_[:200],t=time.strftime('%Y-%m-%d %H:%M',time.gmtime())); wjson(p_,S_); conf.setdefault('engine_safety',{})[k_]=v_
        r_=dict(ok=True,key=k_,value=v_,was=cur_)
        if ALG.on(conf.get('enforce')): ALG.approve_part(HOME,'engine',eng_part(),'safety',route='engine',limits={k_:v_,'was':cur_,'reason':why_[:120]},by='user',via='page')      # V0.11 stage 1 (MB1A, T4)
    else:
        b_=ACCTS.get(str(b.get('acct') or 'main')) or LVB
        if not b_: return dict(ok=False,error='אין חשבון')
        r_=b_.set_safety(k_,v_,why_)
    override_note(str(b.get('acct') or 'main'),'safety_switch',dict(scope=sc_,key=k_,value=v_,reason=why_[:200]),r_)
    if not _gov and r_.get('ok'): last_word(str(b.get('acct') or 'main'),act='setting',of={'engine':'engine_safety.','enforce':'enforce.'}.get(sc_,'live.safety.')+k_)          # V0.11 last checks (S2E-E1)
    if r_.get('ok') and r_.get('was') is True and r_.get('value') is False: tg(f"⚠️ מתג בטיחות כובה: {k_} ({sc_}). סיבה: {why_[:160]}")
    return r_
def gov_view(): G_=_gov_load(); return dict(ok=True,on=gov_delay_on(),delay_h=float(cfgv('governance','delay_h',24)),pending=list(G_['pending'].values()),done=(G_.get('done') or [])[-10:][::-1])
# ---- V0.11 stage 1, batch MB1A (T4, T3): the manifest of the running code and settings, the audit journal's view, the renewal list
TRAIL={'t':0.,'boot':None}
def trail_manifest():
    """the running manifest: the code, frozen/, the engine's policy-relevant settings and each spot account's (auditlog.manifest)"""
    parts_={'engine':eng_part(running=True)}
    for n_,b_ in list(ACCTS.items()):
        try: parts_['live:'+n_]=POL.subset_live(b_.cfg)
        except Exception: pass
    return ALG.manifest(HOME,parts_,app_dir=os.path.dirname(os.path.abspath(__file__)))
def trail_origin():
    """why the code or the settings may have changed since the last approval: a continue from an earlier folder, a restore, or (the first
    V0.11 start) books written by an earlier version; None: nothing of the kind"""
    if isinstance(CONTINUED,dict) and CONTINUED.get('ok'): return 'continue'
    if isinstance(MIGRATED,dict) and MIGRATED.get('ok') and MIGRATED.get('src'): return 'continue'
    M_=ALG.m_load(HOME)
    if not M_.get('approved') and any(getattr(b_,'_prev_saved_at',None) is not None for b_ in list(ACCTS.values())): return 'upgrade'
    return None
def renewal_routes():
    """T3: the sleeve and deviation routes that are in real money now (the core's live consent is not a route)"""
    out_=[]; A_=LOOP.st.get('authority') or {}
    for n_,b_ in list(ACCTS.items()):
        try:
            st_=b_.st or {}
            if st_.get('mode')!='live': continue
            if ((st_.get('harvest') or {}).get('mode'))=='real': out_.append(dict(route='harvest_real:'+n_,kind='harvest_real',acct=n_))
            sw_=b_.swing_state() if hasattr(b_,'swing_state') else dict(real=bool((st_.get('swing_ok') or {}).get('on')))
            if sw_.get('real'): out_.append(dict(route='swing',kind='swing',acct=n_))
            if b_.cfg.get('lab_rules'): out_.append(dict(route='lab_rule',kind='lab_rule',acct=n_,rules=list(b_.cfg.get('lab_rules') or [])[:10]))
            if (st_.get('experiment') or {}).get('state')=='on': out_.append(dict(route='experiment',kind='experiment',acct=n_))
        except Exception as e_: log('renewals',n_,repr(e_)[:160])
    try:
        if ES('one_down_only',True) and CNS.approved(one_paper().st.get('route')) and one_on_real(): out_.append(dict(route='one_real',kind='one_real',acct='main'))
    except Exception: pass
    try:
        if (AIB.st.get('authority') or {}).get('on'): out_.append(dict(route='ai_authority',kind='ai_authority',acct='main',by='authority' if A_.get('ai_by_authority') else None))
    except Exception: pass
    for n_,m_ in list((MARG or {}).items()):
        try:
            if m_.st.get('stage')=='live': out_.append(dict(route='margin_live',kind='margin_live',acct=n_))
        except Exception: pass
    try:
        # a level 2 the authority set goes back daily (S0-21, _ladder_own); MB1A fix round: the list is built before that daily runs, so a level 2
        # the authority set is marked as the authority's (by), never read as the owner's approval
        if LOOP.level()>=2:
            try: by_='authority' if AUTH.ladder_by_authority() else None
            except Exception: by_=None
            out_.append(dict(route='autonomy',kind='autonomy',acct='main',by=by_))
    except Exception: pass
    return out_
def trail_boot():
    """once at the start (enforce.audit): the manifest checked against the approved one (enforce.manifest_guard: shadow records, nothing
    held), and the renewal list built at the first V0.11 start. A record only."""
    if not ALG.on(conf.get('enforce')): return None
    out_={}
    try:
        cur_=trail_manifest(); rid_=LV.LiveBot._restore_id(f'{HOME}/state/restored.json')
        r_=ALG.check(HOME,cur_,EN('manifest_guard'),origin=trail_origin(),version=PKG,restore_id=rid_ or None); out_['manifest']=r_
        if r_.get('new') and r_.get('would'): trail_would(r_)
    except Exception as e_: out_['manifest']=dict(error=repr(e_)[:200]); log('trail manifest',traceback.format_exc()[-300:])
    try:
        G_=_gov_load(); cr_=CNSN.log_tail(100000); new_=not os.path.exists(f'{HOME}/state/renewals.json')
        R_=out_['renewals']=ALG.renewals_build(HOME,renewal_routes(),G_.get('done') or [],cr_)
        if new_ and (R_.get('listed') or R_.get('excluded')):
            tg(f"🧾 רשימת החידוש של מסלולי הכסף האמיתי (V0.11): {len(R_.get('listed') or [])} מסלולים שהפעלת יחודשו באישור שלך עד {R_.get('deadline_s')} UTC"
               +(f"; {len(R_.get('excluded') or [])} בלי רישום של אישור שלך" if R_.get('excluded') else '')+'. בשלב הזה זו רשימה בלבד: שום דבר לא נאכף.')
    except Exception as e_: out_['renewals']=dict(error=repr(e_)[:200]); log('trail renewals',traceback.format_exc()[-300:])
    TRAIL['boot']=out_; TRAIL['t']=time.time(); return out_
def trail_would(r_):
    """a new manifest difference in shadow: one would-record per live account (what M3 would do) and one message"""
    w_=r_.get('would'); d_=', '.join(ALG.diff_he(r_.get('diff')))      # MB1A fix round: in Hebrew (the first round sent 'part:live:main')
    txt_=(('(צל) גרסה עם בדיקת הטביעה עלתה לראשונה על מצב של גרסה קודמת: ' if r_.get('diff')==['bootstrap'] else f'(צל) הקוד או ההגדרות השתנו מאז האישור שלך ({d_}): ')
          +('היה ממתין לאישורך, בלי כניסות חדשות; יציאות ממשיכות' if w_=='wait' else 'היה עוצר עד אישורך (שינוי שלא דרך הדף או השדרוג)')
          +'. בצל לא נעצר דבר. לאישור: דף בקרה, "אישור הקוד וההגדרות שרצים".')
    for n_,b_ in list(ACCTS.items()):
        try:
            if b_.st.get('mode')=='live': b_._block('manifest_would',txt_,sleeve='*',side='buy')
        except Exception: pass
    try: tg('🧾 '+txt_)
    except Exception: pass
def trail_tick():
    """every hour (the heartbeat): the manifest again (a hand edit while the bot runs is a change by another path)"""
    if not ALG.on(conf.get('enforce')) or time.time()-float(TRAIL.get('t') or 0)<3600: return None
    TRAIL['t']=time.time()
    try:
        b_=ACCTS.get('main') or LVB
        if b_ is not None: _glide_cfg(b_.cfg)          # (S2F fix round: a deposit plan that was changed by hand stops ruling with the check that finds it)
    except Exception as e_: log('glide plan',repr(e_)[:160])
    r_=ALG.check(HOME,trail_manifest(),EN('manifest_guard'),version=PKG)
    if r_.get('new') and r_.get('would'): trail_would(r_)
    d_=time.strftime('%Y-%m-%d',time.gmtime())
    if TRAIL.get('vday')!=d_:                 # once a UTC day the whole chain is read again (the page checks only what was appended since)
        TRAIL['vday']=d_; v_=ALG.verify(HOME); TRAIL['verify']=v_
        if not v_.get('ok'): tg(f"⚠️ יומן הביקורת (state/audit.jsonl) לא עובר את הבדיקה בשורה {v_.get('bad')}: {v_.get('why')}. שורה ישנה שונתה או נמחקה.")
    return r_
def trail_account(name_,op_):
    """V0.11 stage 1 (MB1A fix round, T4): an account added or removed on the page is an approved change path, as every other page setting: its
    approval record and its manifest part (added, or taken out of the approved baseline) in one step. The first round left the new part
    unapproved, so within the hour the check read it as a change by another path (would_halt, a phone message, manifest_would in every live
    account). A margin account is not a part of the manifest. A record: it never raises."""
    if not ALG.on(conf.get('enforce')): return None
    try:
        if op_=='add':
            b_=ACCTS.get(name_)
            if b_ is None: return None
            return ALG.approve_part(HOME,'live:'+name_,POL.subset_live(b_.cfg),'account_add',route='live:'+name_,limits=dict(op='add',acct=name_),by='user',via='page')
        return ALG.approve_part(HOME,'live:'+name_,None,'account_remove',route='live:'+name_,limits=dict(op='remove',acct=name_),by='user',via='page',remove=True)
    except Exception as e_: log('trail account',name_,repr(e_)[:160]); return None
def trail_view():
    v_=ALG.view(HOME); v_['enforce']={k_:EN(k_) for k_ in POL.ENFORCE}
    v_['guards']={n_:(b_.guard_view() if hasattr(b_,'guard_view') else None) for n_,b_ in list(ACCTS.items())}
    # V0.11 stage 2 (S2A): the gate, the trading states and the monitors of every account (records)
    v_['gate']={n_:(b_.gate_view() if hasattr(b_,'gate_view') else None) for n_,b_ in list(ACCTS.items())}
    v_['states']={n_:(b_.states_view() if hasattr(b_,'states_view') else None) for n_,b_ in list(ACCTS.items())}
    v_['monitors']={n_:(b_.monitors_view() if hasattr(b_,'monitors_view') else None) for n_,b_ in list(ACCTS.items())}
    # V0.11 stage 2 (S2B): the collar with the venue ladder and the sentinel, the flow brake and the headroom of every account (records)
    v_['collar']={n_:(b_.collar_view() if hasattr(b_,'collar_view') else None) for n_,b_ in list(ACCTS.items())}
    v_['flow']={n_:(b_.flow_view() if hasattr(b_,'flow_view') else None) for n_,b_ in list(ACCTS.items())}
    v_['headroom']={n_:(b_.headroom_view() if hasattr(b_,'headroom_view') else None) for n_,b_ in list(ACCTS.items())}
    v_['venuewatch']=(rjson(f'{HOME}/state/venuewatch.json',{}) or {}).get('last')
    # V0.11 stage 2 (S2C): the send path (M8), the envelope (M9), the rule inventory with the sleeves' controllers (T1) and the harm monitors (T5)
    v_['sendpath']={n_:(b_.sendpath_view() if hasattr(b_,'sendpath_view') else None) for n_,b_ in list(ACCTS.items())}
    v_['envelope']={}
    for n_ in list(ACCTS):
        try: v_['envelope'][n_]=env_view(n_)
        except Exception as e_: v_['envelope'][n_]=dict(error=repr(e_)[:120])
    v_['sleeves']={n_:sleeve_view(n_) for n_ in list(ACCTS)}
    return v_
def trail_approve(b):
    """the owner approves the running code and settings (after an upgrade, a restore or a change by another path): consent 'manifest'"""
    if not consent_ok('manifest',b): return dict(ok=False,error=consent_err('manifest'),need_confirm=True)
    if not ALG.on(conf.get('enforce')): return dict(ok=False,error='יומן הביקורת כבוי (enforce.audit)')
    r_=ALG.approve_pending(HOME,trail_manifest(),by='user',via='page'); override_note('*','manifest_approve',dict(diff=r_.get('diff')),r_)
    if r_.get('ok') and glide_plan_state()['why']=='plan_unapproved': r_['note']='תוכנית ההפקדות שנכתבה ביד לא מאושרת בלחיצה הזו: שמור אותה בכרטיס "חוגת גלישה" בדף סיכון (הגדלה ממתינה 24 שעות)'          # S2F fix round: a raise never goes around the 24 hours
    return r_
def policy_view():
    """M1: the switch registry with the values now (the management page reads it)"""
    b_=ACCTS.get('main') or LVB
    return POL.view(live_cfg=(b_.cfg if b_ else None),engine_vals=dict(conf.get('engine_safety') or {}),enforce_vals=conf.get('enforce'),guardian_vals=conf.get('guardian'))
# ---- V0.11 stage 1, batch P58 (the owner's decision, task 58): the minimum-move policy, the fee alert, the rules page and the tax profile
# The reason the rules page gives the setters with each change. M1 asks for a typed reason before a safety switch is turned off; on the rules
# page the owner decided "no typing" (task 58): the click (consent rules_edit) stands for the reason, and this text, written into the journal
# with every change, says so (fix round: the conflict with M1's rule is stated here, in config.example.json and on the page)
RULES_WHY='דף הכללים: אישור בלחיצה, בלי הקלדה (החלטת הבעלים, משימה 58: הלחיצה במקום הסיבה המוקלדת של M1)'
RULES_RISK=('risk_dial','max_equity_usd','max_order_usd','lab_trial_share','reprice_minutes')       # the account limits the rules page sets (set_risk)
def mm_mrt(b_=None):
    """the rolling measured round trip of an account (the main one by default) for the 'measured' mode; None when nothing is measured.
    Fix round: not under costs.py's round trip (state/costs.json: the taker fee and the slippage of a market buy, the maker fee out)"""
    b_=b_ or LVB
    try: return MMV.measured_rt(b_.fee_model(),CST.load(HOME)) if b_ else None
    except Exception: return None
def mm_ladder_fee(b_):
    """the fee an account's real harvest ladder builds its stage-0 floor from (2 x fee + 0.3%): the one saved when real mode started
    (harvest.real.fee; it is not refreshed when the measured fee changes), None without a real ladder"""
    try:
        R_=((b_.st or {}).get('harvest') or {}).get('real')
        return float(R_['fee']) if isinstance(R_,dict) and R_.get('fee') is not None else None
    except Exception: return None
def mm_fee_now(b_):
    """the fee the account's real-money harvest floor is built from now: its real ladder's (when it has one), else its fee now (what a ladder
    started now would save). The pages' "harvest floor now" uses it (fix round: they used the fee now also when the ladder had another)."""
    if b_ is None: return None
    f_=mm_ladder_fee(b_)
    if f_ is not None: return f_
    try: return b_._hv_fee()
    except Exception: return None
def mm_ctx():
    """V0.11 stage 1 (P58 fix round): every (account, fee, measured round trip) a move_policy change acts on. The section is global (every
    account gets it), and each account's real-money harvest floor is built from its real ladder's saved fee and, for a ladder started later,
    from its fee now; both are judged. The rules page judged only the main account at its fee now, so a ladder that kept the declared 0.25%
    while 0% was measured, or another account paying 0.25%, had its floor lowered at once."""
    out_=[]
    for n_,b_ in (list(ACCTS.items()) or ([('main',LVB)] if LVB is not None else [])):
        if b_ is None: continue
        mrt_=mm_mrt(b_); fs_=[]
        try: fs_.append(float(b_._hv_fee()))
        except Exception: fs_.append(None)
        lf_=mm_ladder_fee(b_)
        if lf_ is not None and lf_ not in fs_: fs_.append(lf_)
        for f_ in fs_: out_.append((n_,f_,mrt_))
    return out_ or [(None,None,None)]
def mm_pending(skip=None):
    """the move_policy values the rules page's waiting requests will set when they come due: [(key, value)] (skip: one request's kind)"""
    out_=[]
    try:
        for kd_,p_ in (_gov_load().get('pending') or {}).items():
            a_=(p_ or {}).get('args') or {}; k_=str(a_.get('key') or '')
            if str(kd_).startswith('rules:') and kd_!=skip and k_.startswith('move_policy.'): out_.append((k_[len('move_policy.'):],a_.get('value')))
    except Exception: pass
    return out_
def mm_use(kind,stage0):
    """one engine decision's threshold under the policy (minmove.use), with the display switch; None = stage 0 exactly (the policy off and
    the display switch off) or the policy unreadable"""
    try:
        u_=MMV.use(kind,stage0,conf.get('move_policy'),mm_mrt()); u_['fee_hidden']=bool(ES('fee_display_min_move',True))
        return None if (u_['mode']=='off' and not u_['fee_hidden']) else u_
    except Exception: return None
def mm_board(): return mm_use('cost_gate',MMV.STAGE0_FIXED['cost_gate'])
def mm_board_rec(rows):
    """shadow: a record when the minimum move would open or close the cost gate otherwise (at most once an hour while it lasts)"""
    try:
        if MMV.mode(conf.get('move_policy'))!='shadow': return
        g_=next((r_ for r_ in rows or [] if r_.get('key')=='cost_gate' and 'would_open' in r_),None)
        if g_ and bool(g_['would_open'])!=bool(g_['open']):
            MMV.record(f'{HOME}/state','cost_gate',MMV.STAGE0_FIXED['cost_gate'],MMV.policy_value(conf.get('move_policy')),key='gate',every=3600,ctx=dict(open=bool(g_['open']),would_open=bool(g_['would_open'])))
    except Exception: pass
def mm_missed():
    """the missed report's NEED under the policy (None = stage 0 exactly)"""
    u_=mm_use('missed_need',MS.NEED)
    return u_ if u_ is not None and u_['mode']!='off' else None
FEEC={'t':0.}
def fee_charge_state(name=None):
    try: d_=json.load(open(f'{HOME}/state/fee_charge.json',encoding='utf-8'))
    except Exception: d_={}
    return d_.get(name) if name else d_
def _fee_rates(st_):
    """[(key, rate, t)]: every fee above 0 among the live fills of the account's last 200 cost records: the rate the exchange reported or the
    balance check booked (fee_rate), and a fee taken from a trading-fee balance (fee_raw ...Balance..., X4 L2d). key = the fill and the rate,
    so a fee booked later on the same fill is a new key."""
    out_=[]
    for c_ in (st_.get('costs') or [])[-200:]:
        try:
            if not isinstance(c_,dict) or c_.get('mode')!='live': continue
            r_=[]
            if c_.get('fee_rate') is not None and (c_.get('fee_verified') or float(c_.get('fee') or 0)>0): r_.append(float(c_.get('fee_rate') or 0))
            if isinstance(c_.get('fee_raw'),dict):          # a fee taken from a trading-fee balance (a promotion being used up) is a fee too
                n_usd_=float(c_.get('qty') or 0)*float(c_.get('px') or 0)
                for fk_,fv_ in c_['fee_raw'].items():
                    if 'fee' in str(fk_).lower() and 'balance' in str(fk_).lower() and n_usd_>0 and float(fv_ or 0)>0: r_.append(float(fv_)/n_usd_)
            for x_ in r_:
                if x_>1e-9: out_.append((f"{c_.get('cid')}|{c_.get('t')}|{round(x_,7)}",x_,c_.get('t')))
        except Exception: continue
    return out_
def fee_charge_watch():
    """V0.11 stage 1 (P58, engine_safety.fee_charge_alert): the owner is told when CEX.IO starts charging: a live fill of an account whose fee
    is above 0 (as the exchange reported it, as the balance check booked it, or taken from a trading-fee balance). One alert per account and
    new highest rate (state/fee_charge.json); the fees themselves stay in the ledger. Off: nothing is checked (stage 0).
    Fix round: only fills not seen before count (the state keeps the fills it has seen). The first check of an account (no state for it: the
    first run, or the file lost or corrupt) takes the fills older than a day as history, recorded without an alert (it alerted on any old
    taker fill and said CEX.IO "starts charging"); a fill of the last day still alerts. The measured maker and taker medians are no longer a
    trigger of their own (they come from the same fills, old ones included). The text says what decides now: in shadow and off the fee still
    decides (the minimum move only records), so it does not say the decisions ignore the fee."""
    if not ES('fee_charge_alert',True): return None
    FEEC['t']=time.time(); D_=fee_charge_state() or {}; out_={}
    for n_,b_ in list(ACCTS.items()):
        try:
            st_=b_.st or {}
            if st_.get('mode')!='live': continue
            R_=_fee_rates(st_); out_[n_]=max([x_[1] for x_ in R_]+[0.])
            p0_=D_.get(n_); first_=not isinstance(p0_,dict); p_=dict(p0_) if not first_ else dict(rate=None)
            seen_=list(p_.get('seen') or []); ss_=set(seen_); now_=time.time(); new_=[]; hist_=[]
            for k_,x_,t_ in R_:
                if k_ in ss_: continue
                ss_.add(k_); seen_.append(k_)
                try: old_=first_ and (t_ is None or float(t_)<now_-86400)
                except Exception: old_=first_
                (hist_ if old_ else new_).append((x_,t_))
            if first_: p_.update(base_t=round(now_),base_ts=time.strftime('%Y-%m-%d %H:%M',time.gmtime(now_)),hist=round(max([x_ for x_,_ in hist_]+[0.]),6) or None)
            mx_=max([x_ for x_,_ in new_]+[0.])
            alert_=mx_>1e-9 and (p_.get('rate') is None or mx_>float(p_['rate'])*1.05+1e-7)
            if alert_:
                tf_=max([float(t_) for x_,t_ in new_ if x_>=mx_-1e-12 and isinstance(t_,(int,float))]+[0.])
                p_.update(rate=round(mx_,6),t=round(now_),ts=time.strftime('%Y-%m-%d %H:%M',time.gmtime(now_)),n=len(new_),fill_ts=time.strftime('%Y-%m-%d %H:%M',time.gmtime(tf_)) if tf_ else None)
            if first_ or alert_ or len(seen_)!=len(p_.get('seen') or []):
                p_['seen']=seen_[-500:]; D_[n_]=p_; wjson(f'{HOME}/state/fee_charge.json',D_)
            if not alert_: continue
            md_=MMV.mode(b_.cfg.get('move_policy') if isinstance(getattr(b_,'cfg',None),dict) else conf.get('move_policy'))
            at_=f" (מילוי מ-{p_['fill_ts']} UTC)" if p_.get('fill_ts') else ''
            if md_ in ('on','measured'):
                tx_=(f"⚠️ CEX.IO גובה עמלה בחשבון {getattr(b_,'label',n_)}: {mx_*100:.3f}%{at_}. ההחלטות של הבוט לא סופרות עמלה עכשיו "
                     +(f"(תנועה מינימלית {MV()['min_move_pct']:g}%)" if md_=='on' else '(עלות נמדדת)')+": בדוק את דף הכללים (/rules) ואם צריך העלה את התנועה המינימלית או עבור למצב 'עלות נמדדת'.")
            else:
                tx_=(f"⚠️ CEX.IO גובה עמלה בחשבון {getattr(b_,'label',n_)}: {mx_*100:.3f}%{at_}. כרגע העמלה עדיין קובעת את ההחלטות (התנועה המינימלית במצב "
                     +('צל: רק נרשם מה היא הייתה משנה' if md_=='shadow' else 'כבוי')+"). לפני שתפעיל את התנועה המינימלית בדף הכללים (/rules), ודא שהיא גדולה מהעלות.")
            alert('money',tx_)
        except Exception as e_: log('fee charge watch',n_,repr(e_)[:160])
    return out_
def MV(): return MMV.cfg_of(conf.get('move_policy'))
def live_move(b_):
    """the policy as the live page shows it for one account (its fee for the harvest floor, its measured round trip)"""
    try: return MMV.view(b_.cfg.get('move_policy'),fee=mm_fee_now(b_),mrt=mm_mrt(b_),fee_hidden=bool(ES('fee_display_min_move',True)),charge=fee_charge_state(b_.name))
    except Exception as e_: return dict(ok=False,error=type(e_).__name__)
def tax_profile():
    """the owner's generic tax rule type, or None while it is not set ("set later"): the analyses stay generic until then"""
    v_=str((conf.get('tax') or {}).get('profile') or '')
    return v_ if v_ and v_ in POL.TAX_TYPES else None
def _rules_log(rec):
    try:
        os.makedirs(f'{HOME}/state',exist_ok=True)
        with open(f'{HOME}/state/rules_log.jsonl','a',encoding='utf-8') as f_: f_.write(json.dumps(dict(t=time.strftime('%Y-%m-%d %H:%M:%S',time.gmtime()),**rec),ensure_ascii=False,default=str)+'\n')
    except Exception: pass
def rules_log(n=60):
    try: L_=open(f'{HOME}/state/rules_log.jsonl',encoding='utf-8').read().splitlines()[-n:]
    except Exception: return []
    out_=[]
    for l_ in reversed(L_):
        try: out_.append(json.loads(l_))
        except Exception: pass
    return out_
def _rules_scope(key):
    """(scope, name) of a registry key for the rules page's setter; scope None = shown, not set here (config.json)"""
    k_=str(key or '')
    for pre_,sc_ in (('live.safety.','live'),('engine_safety.','engine'),('enforce.','enforce'),('move_policy.','move'),('tax.','tax')):
        if k_.startswith(pre_): return sc_,k_[len(pre_):]
    if k_.startswith('live.') and k_[5:] in RULES_RISK: return 'risk',k_[5:]
    return None,k_
def _rules_now(sc_,k_,acct_):
    b_=ACCTS.get(acct_) or LVB
    if sc_=='move': return MV().get(k_)
    if sc_=='tax': return str((conf.get('tax') or {}).get(k_) or '')
    if sc_=='risk': return (b_.dial_own() if k_=='risk_dial' else b_.cfg.get(k_,(POL.spec('live.'+k_) or {}).get('default'))) if b_ else None
    return _switch_now(sc_,k_,acct_)
def _rules_store(fname,sec_,k_,v_,cur_):
    p_=f'{HOME}/state/{fname}'
    try: S_=json.load(open(p_,encoding='utf-8'))
    except Exception: S_={}
    S_[k_]=dict(v=v_,was=cur_,reason=RULES_WHY,t=time.strftime('%Y-%m-%d %H:%M',time.gmtime())); wjson(p_,S_); conf.setdefault(sec_,{})[k_]=v_
def rules_apply(key,value,acct_='main',why=RULES_WHY):
    """one value of the rules page, applied now through the setter of its scope (the same setters the safety and live pages use)"""
    sc_,k_=_rules_scope(key); b_=ACCTS.get(acct_) or LVB
    if sc_ is None: return dict(ok=False,code='read_only',error='את הערך הזה משנים ב-config.json (לא מהדף)')
    if sc_ in ('live','engine','enforce'):
        return safety_switch_set(dict(scope=sc_,acct=acct_,key=k_,value=value,reason=why),_gov=True)
    if sc_=='risk':
        if not b_: return dict(ok=False,error='אין חשבון')
        r_=b_.set_risk(**{k_:value})
        if r_.get('ok'): ACM.save_settings(b_.name,r_['cfg'])
        return r_
    cur_=_rules_now(sc_,k_,acct_)
    if sc_=='move':
        r0_=MMV.validate(k_,value)
        if not r0_['ok']: return r0_
        _rules_store('move_policy_set.json','move_policy',k_,r0_['value'],cur_)
        for x_ in list(ACCTS.values()):
            try: x_.cfg['move_policy']=dict(conf.get('move_policy') or {})
            except Exception: pass
    else:
        r0_=POL.validate('tax.'+k_,value)
        if not r0_['ok']: return r0_
        _rules_store('tax_set.json','tax',k_,r0_['value'],cur_)
    if ALG.on(conf.get('enforce')): ALG.approve_part(HOME,'engine',eng_part(),'rules',route='engine',limits={key:r0_['value'],'was':cur_,'reason':why[:120]},by='user',via='page')
    return dict(ok=True,key=key,value=r0_['value'],was=cur_)
def rules_loosens(key,cur_,new_,acct_='main'):
    """(True, rows) when the change makes trading more aggressive: a lower minimum move or a mode that lowers a real-money floor (minmove), a
    safety switch off, a mechanism down, a limit raised or a sleeve turned on (policy.loosens); the tax profile never trades"""
    sc_,k_=_rules_scope(key)
    if sc_=='tax': return False,[]
    if sc_=='move':
        # fix round: judged in every account, at every fee a real-money floor is built from, and from every state the waiting requests can
        # leave the policy in (minmove.judge); the floors it can leave are kept with the request (checked again when it is due)
        a_,r_,f_=MMV.judge(MV(),k_,new_,mm_ctx(),mm_pending())
        return a_,r_
    if POL.loosens(key,cur_,new_): return True,[]
    if not POL.has_direction(key) and not POL.same_value(cur_,new_):
        # fix round: a rule with no declared risk direction (core_band, min_buffer, quote_policy ...) cannot be judged: a change waits as one
        # that raises risk (the page said a lower % waits; these applied at once)
        return True,[dict(kind='direction',he='לכלל הזה אין כיוון סיכון מוצהר: השינוי ממתין כמו שינוי שמגדיל סיכון',lower=True,unknown=True)]
    return False,[]
def rules_set(b):
    """V0.11 stage 1 (P58): one rule or percentage from the rules page. The approval is a click (consent 'rules_edit', no typing); the value is
    checked against its declaration (policy.validate / minmove.validate); a change that makes trading more aggressive waits the 24-hour
    governance (engine_safety.rules_gov; cancellable on the control page), one that lowers risk applies at once; every request, applied,
    waiting or refused, is written to state/rules_log.jsonl (and the audit journal)."""
    key_=str(b.get('key') or ''); v_=b.get('value'); acct_=str(b.get('acct') or 'main')
    if not CNSN.ok('rules_edit',b.get('confirm')): return dict(ok=False,error=CNSN.err('rules_edit'),need_confirm=True)
    sc_,k_=_rules_scope(key_)
    if sc_ is None: r_=dict(ok=False,code='read_only',error='את הערך הזה משנים ב-config.json (לא מהדף)'); _rules_log(dict(key=key_,value=v_,acct=acct_,result='refused',error=r_['error'])); return r_
    if POL.spec(key_) is None: return dict(ok=False,code='unknown',error='כלל לא מוכר')
    r0_=MMV.validate(k_,v_) if sc_=='move' else POL.validate(key_,v_)
    if not r0_['ok']: _rules_log(dict(key=key_,value=v_,acct=acct_,result='refused',code=r0_.get('code'),error=r0_.get('error'))); return r0_
    nv_=r0_['value']; cur_=_rules_now(sc_,k_,acct_)
    agg_,rows_=rules_loosens(key_,cur_,nv_,acct_)
    if agg_ and (ES('rules_gov',True) or POL.always_waits(key_)) and gov_delay_on():          # (S2F: leaving 'on' of the glide always waits)
        fl_=None
        if sc_=='move': fl_=MMV.judge(MV(),k_,nv_,mm_ctx(),mm_pending())[2]
        ft_=MMV.floors_text(rows_) if sc_=='move' else ''
        he_=f'דף הכללים: {key_} {cur_} → {nv_}'+(f' (חשבון {acct_})' if sc_ in ('live','risk') else '')+(f' · רצפה בכסף אמיתי: {ft_}' if ft_ else '')+(switch_money_he(k_,nv_) if sc_=='enforce' else '')
        ka_=acct_ if sc_ in ('live','risk') else 'main'          # fix round: a section shared by every account waits as one request, whichever account the page shows
        r_=gov_request('rules:'+ka_+':'+key_,he_,dict(key=key_,value=nv_,acct=acct_,**({'floors':fl_} if fl_ is not None else {})))
        _rules_log(dict(key=key_,was=cur_,value=nv_,acct=acct_,result='pending' if r_.get('ok') else 'refused',aggressive=True,moves=rows_,at=r_.get('at'),error=r_.get('error')))
        return dict(r_,aggressive=True,moves=rows_)
    r_=rules_apply(key_,nv_,acct_)
    if r_.get('ok'): last_word(acct_,act='setting',of=key_)          # V0.11 last checks (S2E-E1): the value he set now is his last word on it (the value it already has, too)
    _rules_log(dict(key=key_,was=cur_,value=nv_,acct=acct_,result='applied' if r_.get('ok') else 'refused',aggressive=bool(agg_),moves=rows_,error=None if r_.get('ok') else r_.get('error')))
    return dict(r_,aggressive=bool(agg_),moves=rows_)
def _gov_rules_apply(k_,p_):
    """a due request of the rules page (24 hours after it was asked), applied by the same setter"""
    a_=p_.get('args') or {}
    if str(a_.get('key') or '').startswith('move_policy.') and isinstance(a_.get('floors'),dict):
        # fix round: checked again when due. A floor it would lower now below the one shown when it was asked (the fee or the measured cost
        # moved, another value changed meanwhile) did not wait its own 24 hours: not applied, the owner asks again
        k_m_=str(a_['key'])[len('move_policy.'):]; v_m_=MMV.validate(k_m_,a_.get('value'))
        bad_=MMV.due_check(MV(),k_m_,v_m_.get('value'),mm_ctx(),a_['floors']) if v_m_.get('ok') else []
        if bad_:
            x_=bad_[0]; e_=(f"{x_.get('he')}: הרצפה הייתה יורדת עכשיו ל-{x_['now_pct']:g}%, מתחת למה שהוצג כשביקשת ({x_.get('shown_pct') if x_.get('shown_pct') is not None else 'לא ירדה אז'}"
                            f"{'%' if x_.get('shown_pct') is not None else ''}). לא הופעל; אפשר לבקש שוב (24 שעות עם המספרים של עכשיו).")
            _rules_log(dict(key=a_.get('key'),value=a_.get('value'),acct=a_.get('acct'),result='failed_after_wait',code='floor_lower',moves=bad_[:6],error=e_))
            return dict(ok=False,code='floor_lower',error=e_)
    r_=rules_apply(a_.get('key'),a_.get('value'),str(a_.get('acct') or 'main'),why='דף הכללים: בקשה שהמתינה 24 שעות')
    _rules_log(dict(key=a_.get('key'),value=a_.get('value'),acct=a_.get('acct'),result='applied_after_wait' if r_.get('ok') else 'failed_after_wait',error=None if r_.get('ok') else r_.get('error')))
    return r_
RISK_WIDE=('risk_dial','max_equity_usd','max_order_usd','lab_trial_share')      # the live page's limits with a direction of risk (policy.LIMITS 'up')
def risk_gov(bot,kw):
    """V0.11 stage 1 (MB1A fix round, M1, enforce.switch_gov): the live page's caps go through the same rule as the safety switches. Widening one
    (a higher dial, a higher cap or the cap removed: 0 = none) raises risk: 'on' = it waits governance.delay_h hours as the request risk:<acct>
    (cancellable on the control page) and the rest of the save applies now; 'shadow' (the default) = it applies at once, as stage 0, and the wait
    it would have made is journaled (would_wait, after the save succeeded); 'off' = stage 0. Tightening applies at once. Returns dict(now: the
    values set_risk gets now, wait and rec: {key: (now, new)}). The rules page has its own wait (engine_safety.rules_gov) and does not come here."""
    m_=EN('switch_gov'); up_={}
    if m_!='off':
        for k_ in RISK_WIDE:
            v_=kw.get(k_)
            if v_ is None: continue
            try:
                r0_=POL.validate('live.'+k_,v_)
                if not r0_['ok']: continue                     # set_risk answers it (enforce.registry)
                cur_=_rules_now('risk',k_,bot.name)
                if POL.loosens('live.'+k_,cur_,r0_['value']): up_[k_]=(cur_,r0_['value'])
            except Exception: continue
    wait_=up_ if (up_ and m_=='on' and gov_delay_on()) else {}
    return dict(now={k_:(None if k_ in wait_ else v_) for k_,v_ in kw.items()},wait=wait_,rec=up_ if (up_ and not wait_ and m_=='shadow') else {})
def risk_now(bot):
    """the live page's caps and the lab's rules as they are (before a save: risk_word)"""
    o_={k_:_rules_now('risk',k_,bot.name) for k_ in RULES_RISK}; return dict(o_,lab_rules=[str(x_) for x_ in bot.cfg.get('lab_rules') or []])
def risk_word(bot,was_):
    """(S2E-E1) what the save changed at once is his last word: on the same cap, and a rule of the lab that he took off on the lab"""
    now_=risk_now(bot)
    for k_ in now_:
        if k_!='lab_rules' and not POL.same_value(was_[k_],now_[k_]): last_word(bot.name,act='setting',of='live.'+k_)
    if set(was_['lab_rules'])-set(now_['lab_rules']): last_word(bot.name,act='lab_less')
def risk_gov_after(bot,g_,r_):
    """the save went through: the shadow record of each widened cap, or the governance request of the caps that wait"""
    try:
        if g_.get('rec') and ALG.on(conf.get('enforce')):
            for k_,(c_,v_) in g_['rec'].items(): ALG.append(HOME,'would_wait',dict(what='switch_gov',scope='risk',acct=bot.name,key=k_,value=v_,was=c_,delay_h=float(cfgv('governance','delay_h',24))),fsync=True)
        if g_.get('wait'):
            he_=f'הגבולות בחשבון {bot.name}: '+', '.join(f'{k_} {c_} → {v_}' for k_,(c_,v_) in g_['wait'].items())
            q_=gov_request('risk:'+bot.name,he_,dict(acct=bot.name,values={k_:v_ for k_,(c_,v_) in g_['wait'].items()}))
            return dict(r_,**{k_:q_.get(k_) for k_ in ('pending','at','asked','already','note','kind') if q_.get(k_) is not None},
                        **({'ok':False,'error':q_.get('error')} if q_.get('ok') is False else {}))
    except Exception as e_: log('risk gov',bot.name,repr(e_)[:160])
    return r_
def _gov_risk_apply(k_,p_):
    """a due request of the live page's caps (enforce.switch_gov on), applied by the same setter as the rules page (set_risk, the settings saved)"""
    a_=p_.get('args') or {}; acct_=str(a_.get('acct') or 'main'); out_=dict(ok=True)
    for n_,v_ in (a_.get('values') or {}).items():
        r_=rules_apply('live.'+str(n_),v_,acct_,why='הגבולות בדף החשבון: בקשה שהמתינה 24 שעות')
        if not r_.get('ok'): return r_
        out_=r_
    return out_
def rules_view(acct=None):
    """GET /api/rules (?acct=<account>): the rules page. Every rule and percentage of the registry (M1) with its description, default, bounds
    and value now (an account's own rules: the account asked, the main one by default), which of them the page sets (the rest: config.json),
    the minimum-move policy with each decision's threshold now and its shadow records, the tax profile, the requests waiting for the 24-hour
    governance and the page's own log."""
    b_=(ACCTS.get(str(acct)) if acct else None) or ACCTS.get('main') or LVB
    v_=POL.view(live_cfg=(b_.cfg if b_ else None),engine_vals=dict(conf.get('engine_safety') or {}),enforce_vals=conf.get('enforce'),guardian_vals=conf.get('guardian'),
                move_vals=conf.get('move_policy'),tax_vals=conf.get('tax'))
    for r_ in v_['rows']:
        sc_,k_=_rules_scope(r_['key']); r_['settable']=sc_ is not None
        if sc_=='risk' and b_: r_['now']=_rules_now(sc_,k_,b_.name)
        r_['no_direction']=sc_ not in (None,'move','tax') and not POL.has_direction(r_['key'])          # fix round: a change of it waits (rules_loosens)
    fee_=mm_fee_now(b_)
    G_=_gov_load(); pend_=[p_ for k_,p_ in (G_.get('pending') or {}).items() if str(k_).startswith('rules:')]
    tp_=str((conf.get('tax') or {}).get('profile') or '')
    return dict(ok=True,acct=(b_.name if b_ else None),accts=[dict(name=n_,label=getattr(x_,'label',n_)) for n_,x_ in list(ACCTS.items())],rows=v_['rows'],n=v_['n'],by_scope=v_['by_scope'],bad=v_['bad'],
                move=MMV.view(conf.get('move_policy'),fee=fee_,mrt=mm_mrt(b_),folders=[x_.dir for x_ in list(ACCTS.values())]+[f'{HOME}/state'],fee_hidden=bool(ES('fee_display_min_move',True)),charge=fee_charge_state()),
                tax=dict(profile=tp_,set=bool(tax_profile()),he=POL.TAX_TYPES.get(tp_,''),types=[dict(key=k_,he=h_) for k_,h_ in POL.TAX_TYPES.items()],
                         note='סוג כלל כללי בלבד, בלי שם של מדינה. עד שייקבע, כל ניתוח של מס נשאר כללי (כל סוגי הכללים זה לצד זה).'),
                gov=dict(on=bool(ES('rules_gov',True)) and gov_delay_on(),delay_h=float(cfgv('governance','delay_h',24)),pending=pend_),log=rules_log(),consent='rules_edit',
                note='כל כלל ואחוז, התיאור, ברירת המחדל, הגבולות והערך עכשיו. שינוי שהופך את המסחר לאגרסיבי יותר ממתין 24 שעות (ניתן לביטול בדף הבקרה), וגם שינוי של כלל שאין לו כיוון סיכון מוצהר; הקטנת סיכון חלה מיד. '
                     'האישור בלחיצה, בלי הקלדה (החלטת הבעלים): הלחיצה באה במקום הסיבה המוקלדת שדף הבטיחות מבקש, והיומן רושם זאת.')
def override_note(acct,what,args,r):
    """V0.06: the journal of the user's overrides and the safety changes (state/overrides.jsonl)"""
    try:
        with open(f'{HOME}/state/overrides.jsonl','a',encoding='utf-8') as f_: f_.write(json.dumps(dict(t=time.strftime('%Y-%m-%d %H:%M:%S',time.gmtime()),acct=acct,what=what,args=args,ok=bool((r or {}).get('ok',True))),ensure_ascii=False,default=str)+'\n')
    except Exception: pass
VHX={'h':None,'fday':None}
def venue_agg_job():
    """V0.06: the recorder's closed days reduced to per-minute rows, kept for good (venueagg.py)"""
    if not ES('venue_agg',True): return
    try:
        a_=VAG.aggregate(HOME)
        if a_: log('book aggregates',a_)
    except Exception: log('book aggregates',traceback.format_exc()[-300:])
VWX={'h':None,'d':None}
LEGAL_URLS=(('terms','https://cex.io/legal/terms'),('privacy','https://cex.io/legal/privacy'))
def venue_watch_hourly(fetch=None,now=None):
    """V0.11 stage 2 (S2B, X4, enforce.venue on: records and alerts only): once an hour the keyless get_processing_info (L2b: BTC on bitcoin, or
    every cheap chain of USDC and USDT, closed for more than 6 hours) and get_pairs_info (L3: BTC-USD gone), once a day the Terms and the Privacy
    Policy (L2c: a document of the page with a new date, added or removed, or a withdrawal-only / wind-down sentence that was not there before;
    fix round: the first reading is a baseline, and the text of a page alone is never L3); L3 also when L2a (the main account's ladder) and L2b
    held together for 24 hours. The state is state/venuewatch.json; an alarm is said to the owner, L2a / L2b / L3 with the exit checklist, L2c
    with the names of the documents that changed and the question whether one of them is theirs. A legal page that could not be read is tried
    again at the next hour (4 times a day at most) and shown as not read. It never sells, never withdraws and never places or cancels an
    order. fetch: (kind, arg) -> the answer (tests); the default calls the public endpoints."""
    if EN('venue')=='off': return None
    import venuewatch as VWM
    now=time.time() if now is None else now; h_=int(now//3600); d_=int(now//86400)
    if VWX['h']==h_ and fetch is None: return None
    VWX['h']=h_; W=rjson(f'{HOME}/state/venuewatch.json',{}) or {}
    def get_(kind,arg=None):
        if fetch is not None: return fetch(kind,arg)
        try:
            if kind=='processing': return CEXPUB().pub('get_processing_info',{})
            if kind=='pairs': return set(CEXPUB().pairs().keys())
            if kind=='legal':
                r_=urllib.request.urlopen(urllib.request.Request(arg,headers={'User-Agent':'btc-bot-venuewatch'}),timeout=20).read()
                return r_.decode('utf-8','replace')
        except Exception: return None
    out=dict(t=int(now))
    l2b_=VWM.l2b_step(W,get_('processing'),now); out['l2b']=l2b_
    pairs_=get_('pairs')
    ch_=[]; read_=0
    for nm_,u_ in LEGAL_URLS:
        P_=(W.get('legal') or {}).get(nm_) or {}; n_=int(P_.get('tries') or 0) if P_.get('try_d')==d_ else 0
        if n_>=4 or (n_ and not P_.get('fail')): continue                     # read today, or not readable today
        x_=VWM.l2c_step(W,nm_,get_('legal',u_),now); P_=W['legal'][nm_]; P_.update(try_d=d_,tries=n_+1); read_+=not P_.get('fail')
        if x_: ch_.append(dict(x_,url=u_))
    l2a_=bool(((LVB.st.get('venue_l') or {}).get('flags') or {}).get('l2a')) if LVB is not None else False
    l3_=VWM.l3_step(W,l2a_,l2b_,pairs_,now); out.update(l3=l3_,l2a=l2a_,l2c=ch_,l2c_na=VWM.l2c_na(W),l2c_docs={k_:len(P_.get('docs') or {}) for k_,P_ in (W.get('legal') or {}).items()})
    try:
        # the executor records the L2 buy freeze it would make (enforce.venue_freeze 'shadow'); the owner is told here (tell=False there).
        # Fix round: under the account's lock, as every other engine writer of an account's state (its step may be saving the same dicts)
        if LVB is not None:
            with LVB.lock:
                if l2b_: LVB._venue_l2('l2b',f"{VWM.HE['l2b']} ({W.get('l2b_why')})",tell=False)
                else: LVB.venue_l2_clear('l2b')
                if ch_ or read_: LVB.venue_l2_clear('l2c')                    # a change of a document is the day's own episode
                if ch_: LVB._venue_l2('l2c',VWM.HE['l2c']+'. '+' '.join(VWM.l2c_text(x_,x_['url']) for x_ in ch_),tell=False,extra=dict(pages=[x_['page'] for x_ in ch_],owner_check=True))
    except Exception: log('venue watch freeze record',traceback.format_exc()[-300:])
    try:
        if l2b_ and not W.get('l2b_told'): W['l2b_told']=int(now); tg(f"⚠️ סולם הזירה: {VWM.HE['l2b']} ({W.get('l2b_why')}). {VWM.CHECKLIST}")
        elif not l2b_: W.pop('l2b_told',None)
        for x_ in ch_: tg(f"⚠️ סולם הזירה: {VWM.HE['l2c']}. {VWM.l2c_text(x_,x_['url'])}"[:3800])
        if l3_ and not W.get('l3_told'): W['l3_told']=int(now); tg(f"🛑 סולם הזירה: {VWM.HE['l3']} ({W.get('l3_why')}). הפסק לסחור ב-CEX.IO ומשוך הכול ליעדים שאישרת מראש (הבוט לא מוכר ולא מושך). {VWM.CHECKLIST}")
        elif not l3_: W.pop('l3_told',None)
    except Exception: log('venue watch tell',traceback.format_exc()[-300:])
    W['last']=out
    try: wjson(f'{HOME}/state/venuewatch.json',W)
    except Exception: pass
    return out
def venue_watch_view():
    """V0.11 S2B second fix round (X4): what the hourly watch knows (L2b, L2c, L3 that are on, what could not be read and its last good reading), for the
    control page's line of the ladder: until this round that line said 'OK' while withdrawals were closed or the pair was gone"""
    import venuewatch as VWM
    return VWM.view(rjson(f'{HOME}/state/venuewatch.json',{}) or {},time.time())
def CEXPUB():
    """a keyless CEX.IO client for the public endpoints (BOT_CEX_PUBLIC in tests points nowhere)"""
    import cexapi as CXA
    return CXA.CexSpot()
def venue_health_hourly():
    """V0.06: one line an hour of the venues' health (venueagg.health_row), and the money path's data alerts once a day"""
    h_=time.strftime('%Y-%m-%d %H',time.gmtime())
    if VHX['h']!=h_ and ES('venue_health',True):
        VHX['h']=h_; bn_=(getattr(REC[0],'book_now',None) or {}) if REC[0] else {}
        api_=None
        try: api_=LVB.venue.health() if (LVB and getattr(LVB,'venue',None) is not None) else None
        except Exception: pass
        VAG.health_row(HOME,bn_,api_)
    d_=time.strftime('%Y-%m-%d',time.gmtime())
    if VHX['fday']!=d_ and time.gmtime().tm_hour>=1:
        VHX['fday']=d_; y_=(dt.datetime.now(dt.timezone.utc)-dt.timedelta(days=1)).strftime('%Y-%m-%d')
        G_=(rjson(f'{HOME}/state/funding_gate.json',{}) or {}).get(y_)
        if G_ and G_.get('closed_only_unknown') and ES('data_alerts',True): tg(f"⚠️ נתונים: ה-funding של Binance ל-{y_} לא ידוע, וגם הזירות האחרות לא הספיקו להכריע: שער קניית הטווח נסגר רק בגלל זה.")
AISX={'h':None}
def _brief(x_,n_=1500):
    s_=json.dumps(x_,ensure_ascii=False,default=str); return x_ if len(s_)<=n_ else s_[:n_]+'…'
def aisuper_dossier():
    """V0.06: what the supervisor reads, built from the bot's own records only (no keys, no account ids, no personal data)"""
    D_=dict(version=PKG,made=time.strftime('%Y-%m-%d %H:%M',time.gmtime()))
    def put(k_,fn_,n_=2500,clean_=scrub_ai):
        try: D_[k_]=_brief(clean_('dossier_'+k_,fn_()),n_)          # V0.11 S2D second fix round (X6): no amount of the account goes to a cloud AI; percents, ratios and states do
        except Exception as e_: D_[k_]=f'לא נקרא: {type(e_).__name__}'
    put('rating',lambda: {k_:v_ for k_,v_ in (goal_view() or {}).items() if k_ in ('total','areas','real','infra','why','t_vs_v7','t_vs_v7_raw')},3000)
    def capital_():          # the account's value is the one amount the supervisor is given (its prompt points at capital.equity, S2A); every other one is masked
        v_={k_:v_ for k_,v_ in capital_view().items() if k_!='text'}; c_=scrub_ai('dossier_capital',v_); return dict(c_,**{k_:v_[k_] for k_ in ('equity','cliff','good') if k_ in v_})
    put('capital',capital_,clean_=lambda n_,x_: x_)
    put('attribution',lambda: (attrib_view() or {}).get('windows') or attrib_view(),2500)
    put('costs_week',lambda: (costs_week_view() or {}).get('report'),2000)
    put('slo',lambda: (slo_view() or {}).get('rows',[])[-7:],1500)
    put('loop',lambda: {f_:dict(v=v_.get('verdict'),t=(v_.get('vs_bench') or {}).get('t'),gap=(v_.get('vs_bench') or {}).get('gap_pts'),days=v_.get('days'),l4={k_:(v_.get('l4') or {}).get(k_) for k_ in ('e','mean_bp','passed','futile','ramp')} if v_.get('l4') else None) for f_,v_ in (LOOP.st.get('verdicts') or {}).items()},4000)
    put('trials',lambda: {k_:v_ for k_,v_ in trials_view().items() if k_ in ('n','n_all','families','vault_opens','other_registers','loop_best')},1500)
    def acct_():
        b_=ACCTS.get('main') or LVB; st_=b_.st if b_ else {}
        return dict(mode=st_.get('mode'),halts=[dict(kind=h_.get('kind'),reason=PRV.cut(h_.get('reason'),120,True),entry_only=h_.get('entry_only')) for h_ in (st_.get('halts') or [])],
                    pauses=list((st_.get('pauses') or {}).keys()),warnings=list((st_.get('warnings') or {}).keys()),harvest=(st_.get('harvest') or {}).get('mode'),
                    order_types=st_.get('order_types'),exec_verify={k_:(st_.get('exec_verify') or {}).get(k_) for k_ in ('t','post_only','taker_rate')},
                    events=[dict(t=e_.get('t'),kind=e_.get('kind'),text=PRV.cut(e_.get('text'),160,True)) for e_ in (st_.get('events') or [])[-25:] if e_.get('kind') in ('halt','warn','reject','error','pause','test')])
    put('account',acct_,3000)
    put('data',lambda: dict(onchain=(OCK.get('info') or {}),funding_gate=dict(list((rjson(f'{HOME}/state/funding_gate.json',{}) or {}).items())[-5:]),frozen=[x_['key'] for x_ in frozen_view()['items'] if x_['frozen']]),1500)
    put('magnitude',lambda: {k_:v_ for k_,v_ in (magnitude_view() or {}).items() if k_ in ('alive','now','record','why')},1200)
    put('governance',lambda: gov_view(),800)
    return D_
def aisuper_anomaly():
    """V0.06: an anomaly worth an immediate review, or None"""
    try:
        r_=((slo_view() or {}).get('rows') or [])[-1:]
        if r_ and ((r_[0].get('money_p95_s') or 0)>90 or (r_[0].get('no_decision') or 0)>24 or (r_[0].get('restarts') or 0)>=2): return 'שורת השירות: '+json.dumps(r_[0],ensure_ascii=False)
        b_=ACCTS.get('main') or LVB
        if b_ and any(h_.get('kind')=='kill' for h_ in (b_.st.get('halts') or [])): return 'מתג העצירה האוטומטי נדלק'
        rep_=(costs_week_view() or {}).get('report') or {}
        if rep_.get('vs_assumed_bps') is not None and rep_['vs_assumed_bps']<-20: return f"עלות הביצוע גבוהה מההנחה ב-{-rep_['vs_assumed_bps']} נ״ב לצד"
    except Exception: pass
    return None
TWX=dict(t=0.,busy=False,res=None,told=0.)
def _installs_rows(L_):
    mine_=set(UPG.key_fps(HOME).values())
    return [dict(idx=d_['idx'],name=d_['name'],folder=d_['folder'],version=d_['version'],lineage=d_.get('lineage'),running=bool(d_.get('running')),has_keys=bool(d_.get('has_keys')),
                 live_mode=d_.get('live_mode'),last_active=d_.get('last_active'),same_key=bool(mine_&set((d_.get('key_fp') or {}).values())),moved=bool(d_.get('moved')),
                 quarantined=bool(d_.get('quarantined'))) for d_ in L_]
def twins_tick(force=False):
    """V0.08 (engine_safety.twins_guard): every 10 minutes, the other installs on this computer. One that runs now with a key of the same
    sub-account is a second bot on this balance: the executor blocks new buys (the 'twin' halt, in the halt mode set) and you get a message.
    The list is also what the control page shows (dormant installs with keys can be put in quarantine there)."""
    if not ES('twins_guard',True) or TWX['busy'] or (not force and time.time()-TWX['t']<600): return
    TWX['busy']=True; TWX['t']=time.time()
    def run_():
        try:
            L_=UPG.find_installs(HOME); r_=UPG.twins_check(HOME,L_); TWX['res']=dict(t=time.time(),rows=_installs_rows(L_),twins=[d_['folder'] for d_ in r_['twins']],dormant=[d_['folder'] for d_ in r_['dormant']])
            if r_['twins'] and LVB and LVB.st.get('mode')=='live':
                d_=r_['twins'][0]
                why_=(f"עותק נוסף של הבוט רץ עכשיו במחשב הזה עם מפתח של אותו חשבון: {d_['folder']} (גרסה {d_['version']}). "
                      'שני בוטים על אותה יתרה מבטלים זה לזה פקודות וסופרים את אותו כסף פעמיים. סגור אותו או העבר את המפתחות שלו להסגר בדף בקרה.')
                LVB.halt('twin',why_)
                if time.time()-TWX['told']>3600: TWX['told']=time.time(); tg('⚠️ '+why_)
        except Exception: log('twins',traceback.format_exc()[-300:])
        finally: TWX['busy']=False
    threading.Thread(target=run_,daemon=True).start()
def perf_restart_auto():
    """V0.08 (safety.perf_restart_auto): after continuing a folder of another series, or one that had not run for 3 days, the profit of the
    old folder's start (its deposits, its other bot's trades, the opening gap) is not this bot's: one new starting point, once per continue."""
    if not LVB or LVB.st.get('mode')!='live' or not LVB.safe('perf_restart_auto',True) or not LVB.last_bal or not (LVB.last_quote or {}).get('mid'): return
    if not LVB.st.get('perf_from') and LVB.st.get('perf_auto_lineage')!=1:
        # V0.08: the real account's files already hold rows merged from installs of another series (V0.07 merged four 9.15.x folders; V0.08
        # continued that folder, and the page showed a 50% drawdown that no account had): one new starting point, once
        try:
            fr_=[v_ for v_ in (LIN.load(HOME).get('merged') or {}).values() if v_.get('kind')=='folder' and not UPG.known_lineage(v_.get('version'))
                 and any(str(k_).startswith('state/live/') for k_ in (v_.get('added') or {}))]
        except Exception: fr_=[]
        LVB.st['perf_auto_lineage']=1
        if fr_:
            why_='יומן החשבון כולל שורות שמוזגו מהתקנות מסדרה אחרת ('+', '.join(sorted({str(v_.get('version')) for v_ in fr_}))+')'
            r_=LVB.perf_restart(why=why_,auto=True)
            if r_.get('ok'): (LOOP.st.get('real_twr_anchor') or {}).pop(LVB.name,None); log('perf restart auto',why_)
            return
    try: c_=json.load(open(f'{HOME}/state/continued.json',encoding='utf-8'))
    except Exception: return
    if not c_.get('ok') or LVB.st.get('perf_auto_for')==c_.get('at'): return
    fr_=not UPG.known_lineage(c_.get('version')); idle_=float(c_.get('idle_days') or 0)
    LVB.st['perf_auto_for']=c_.get('at')
    if not (fr_ or idle_>UPG.MAX_IDLE_DAYS): return
    why_=f"המשך מתיקייה {'מסדרה אחרת' if fr_ else f'שלא פעלה {idle_:.0f} ימים'} (גרסה {c_.get('version')})"
    r_=LVB.perf_restart(why=why_,auto=True)
    if r_.get('ok'): (LOOP.st.get('real_twr_anchor') or {}).pop(LVB.name,None); log('perf restart auto',why_)
def startup_audit():
    """V0.08: one answer after a start, instead of fifteen scattered events (13.12): where the state came from, what history was merged
    (and whether the real account's part was left out), other installs, unknown orders held, old fills not booked, opening gaps, the books
    against the exchange, how old the core decision is, caches rebuilt. Verdict ok / warn / bad, and the one action that fits."""
    it=[]; act=None; b0=time.strftime('%Y-%m-%d %H:%M:%S',time.gmtime(STARTED)); add=lambda lv,t: it.append(dict(level=lv,text=t))
    cj=None
    try: cj=json.load(open(f'{HOME}/state/continued.json',encoding='utf-8'))
    except Exception: pass
    if isinstance(CONTINUED,dict) and CONTINUED.get('ask'): add('warn','הבוט לא המשיך לבד תיקייה קודמת ('+'; '.join(CONTINUED.get('why') or [])+'): בחר בטבלת ההתקנות מאיזו תיקייה להמשיך.')
    elif isinstance(CONTINUED,dict) and CONTINUED.get('pending') and cfgv('continuity','safe_move',True):      # V0.11 (S0-23): a continue that waits is told
        add('warn','ההמשך מהתיקייה הקודמת ממתין: '+str(CONTINUED.get('error') or '')[:300])
    elif isinstance(CONTINUED,dict) and CONTINUED.get('ok'):
        fr_=not UPG.known_lineage(CONTINUED.get('version')); idle_=float(CONTINUED.get('idle_days') or 0)
        add('warn' if (fr_ or idle_>UPG.MAX_IDLE_DAYS) else 'ok',f"המצב הגיע מ-{CONTINUED.get('src')} (גרסה {CONTINUED.get('version')}"+(', סדרה אחרת' if fr_ else '')+(f', לא פעלה {idle_:.1f} ימים' if idle_ else '')+').')
        if fr_ or idle_>UPG.MAX_IDLE_DAYS: act='perf_restart'
    for s_ in ((LINEAGE or {}).get('sources') or []) if isinstance(LINEAGE,dict) else []:
        a_=s_.get('added') or {}
        add('info',f"היסטוריה שמוזגה: {s_.get('name')} ({s_.get('version') or '?'}), {s_.get('total',0)} רשומות"+(' — בלי קובצי החשבון האמיתי (חשבון אחר או לא מאומת)' if a_.get('_live_skipped') else ''))
    try:
        iv_=installs_view()
        if iv_.get('twins'): add('bad','בוט נוסף רץ עכשיו עם מפתח של אותו חשבון: '+', '.join(iv_['twins'])+'. סגור אותו או העבר את המפתחות שלו להסגר.'); act=act or 'quarantine'
        if iv_.get('dormant'): add('warn','התקנות עם מפתחות ומוגדרות לכסף אמיתי שלא רצות (יסחרו אם יופעלו): '+', '.join(iv_['dormant'])+'.'); act=act or 'quarantine'
    except Exception: pass
    if LVB:
        ev_=[e_ for e_ in LVB.st.get('events') or [] if str(e_.get('t') or '')>=b0]
        n_=lambda w_: sum(1 for e_ in ev_ if w_ in str(e_.get('text') or ''))
        if n_('לא מבוטלת ב-'): add('warn',f"{n_('לא מבוטלת ב-')} פקודות של הבוט שלא בספרים הוחזקו בלי ביטול ב-15 הדקות הראשונות.")
        if n_('מלפני ההפעלה') : add('info',f"{n_('מלפני ההפעלה')} פקודות ישנות של הבוט טופלו (קושרו או בוטלו).")
        if n_('מילוי ישן'): add('warn',f"{n_('מילוי ישן')} מילויים ישנים לא נרשמו בספרים כי היתרה לא מכילה אותם."); act=act or 'perf_restart'
        if n_('פער פתיחה'): add('warn','שינוי ביתרה אחרי הפסקה ארוכה נרשם כפער פתיחה (לא כהפקדה או משיכה).'); act=act or 'perf_restart'
        rc_=LVB.st.get('reconcile') or {}
        if rc_: add('ok' if rc_.get('ok') else 'bad',f"הביטקוין בבורסה {rc_.get('exchange_btc')} מול הספרים {rc_.get('books_btc')}: "+('תואם.' if rc_.get('ok') else 'לא תואם (בדף החשבון: "יישר את הספרים").'))
        hl_=[h_.get('kind') for h_ in LVB.st.get('halts') or []]
        if hl_: add('warn','חסימות פעילות: '+', '.join(hl_)+'.')
        try:
            ex_=LVB.explain()
            if ex_.get('state')=='stale_decision': add('warn',ex_.get('text'))
        except Exception: pass
        if LVB.st.get('perf_from') and LVB.st['perf_from']>=STARTED and act=='perf_restart': act=None
    import glob as _gl8; inc_=_gl8.glob(f'{HOME}/learn/*.incompatible')+_gl8.glob(f'{HOME}/state/**/*.incompatible',recursive=True)
    if inc_: add('info',f'{len(inc_)} קובצי מטמון מגרסה אחרת לא נקראו והם נבנים מחדש (נשמרו בצד בשם .incompatible).')
    lv_=[x_['level'] for x_ in it]; verdict='bad' if 'bad' in lv_ else 'warn' if 'warn' in lv_ else 'ok'
    act_he=dict(perf_restart='לחץ "נקודת התחלה חדשה לביצועים": הרווח, התשואה והשיא יימדדו מעכשיו, בלי ההיסטוריה המעורבת.',
                quarantine='בטבלת ההתקנות: "העבר מפתחות להסגר" להתקנות האחרות.').get(act)
    return dict(ok=True,verdict=verdict,since=b0,items=it,action=act,action_he=act_he)
def installs_view():
    """V0.08: every install the bot found on this computer, which runs, which holds a key of this account, and a pending choice of where to continue from."""
    r_=TWX.get('res')
    if r_ is None or time.time()-r_.get('t',0)>900:
        L_=UPG.find_installs(HOME); c_=UPG.twins_check(HOME,L_); r_=dict(t=time.time(),rows=_installs_rows(L_),twins=[d_['folder'] for d_ in c_['twins']],dormant=[d_['folder'] for d_ in c_['dormant']])
        TWX['res']=r_
    ask_=cont_=None
    try: ask_=json.load(open(f'{HOME}/state/{UPG.ASK_FILE}',encoding='utf-8')) if not UPG.key_fps(HOME) else None     # asked only while this folder has no keys
    except Exception: pass
    try: cont_=json.load(open(f'{HOME}/state/continued.json',encoding='utf-8'))
    except Exception: pass
    origin_=None
    if cont_ and cont_.get('ok'):
        fr_=not UPG.known_lineage(cont_.get('version'))
        newer_=[x_ for x_ in r_['rows'] if x_['folder']!=cont_.get('src') and x_.get('last_active') and not x_.get('moved') and str(x_['last_active'])>str(cont_.get('at') or '')[:16]]
        origin_=dict(src=cont_.get('src'),version=cont_.get('version'),at=cont_.get('at'),foreign=fr_,
                     text=(f"התיקייה הזו ממשיכה את {cont_.get('src')} (גרסה {cont_.get('version')})"+(': גרסה מסדרה אחרת, ייתכן שהמצב שלה לא מתאים. ' if fr_ else '. ')))
    msgs_=[]
    if r_['twins']: msgs_.append('בוט נוסף רץ עכשיו עם מפתח של אותו חשבון: '+', '.join(r_['twins'])+'. סגור אותו או העבר את המפתחות שלו להסגר.')
    if r_['dormant']: msgs_.append('התקנות שלא רצות אבל מחזיקות מפתחות ומוגדרות לכסף אמיתי (יסחרו אם יופעלו, למשל בהפעלה האוטומטית): '+', '.join(r_['dormant'])+'.')
    return dict(ok=True,rows=r_['rows'],twins=r_['twins'],dormant=r_['dormant'],ask=ask_,origin=origin_,msgs=msgs_,checked=time.strftime('%Y-%m-%d %H:%M',time.localtime(r_['t'])))
def aisuper_job():
    try:
        r_=AISUP.tick(aisuper_dossier,aisuper_anomaly())
        if r_: log('aisuper',{k_:(v_ or {}).get('ok') for k_,v_ in r_.items()})
    except Exception: log('aisuper',traceback.format_exc()[-300:])
    try:                                       # V0.07: the log's new problems, read by the supervisor once a day when there are any
        L_=log_new_problems()
        if L_ and AISUP.cfg.get('on',True) and AISUP.available()[0]:
            r_=AISUP.triage(L_,aisuper_dossier())
            if r_: log('aisuper triage',r_.get('ok'),r_.get('error') or '')
    except Exception: log('aisuper triage',traceback.format_exc()[-300:])
def trials_view():
    """V0.06: the register of trials, with what the other registers tried (the arena's accounts, the factory's ideas, the lessons) and the
    deflation of the loop's best standing: its t after Harvey-Liu for every trial in its family"""
    v_=TRL.view(); ex_={}
    try: ex_['arena_tested']=int(arena().st.get('tested') or 0)
    except Exception: pass
    try: ex_['factory_ideas']=len((fac().st.get('ideas') or {}))
    except Exception: pass
    try: ex_['lessons']=len(x28_loop().st.get('lessons') or {})
    except Exception: pass
    v_['other_registers']=ex_; v_['n_all']=int(v_.get('n') or 0)+sum(ex_.values())
    if ES('goal_cards',True): v_['last']=[dict(r_,label=PRP.G1_NOTE) if r_.get('family')=='harvest_gate' and r_.get('status')=='passed' else r_ for r_ in v_.get('last') or []]          # V0.11 stage 2 (S2F, O13 (a))
    try:
        vv_=LOOP.st.get('verdicts') or {}; best_=max(((f_,(v_x.get('vs_bench') or {}).get('t')) for f_,v_x in vv_.items() if (v_x.get('vs_bench') or {}).get('t') is not None),key=lambda z: z[1],default=None)
        if best_: v_['loop_best']=dict(family=best_[0],**TRLM.Trials.haircut(best_[1],max(TRL.count('loop'),len(vv_))))
    except Exception: pass
    return v_
def _jl_tail(p_,n_=400):
    try:
        with open(p_,'rb') as f_:
            f_.seek(0,2); sz_=f_.tell(); f_.seek(max(0,sz_-n_*1200)); L_=f_.read().decode('utf-8','replace').splitlines()[-n_:]
        out_=[]
        for x_ in L_:
            try: out_.append(json.loads(x_))
            except Exception: pass
        return out_
    except Exception: return []
def aisuper_tool(name,inp):
    """V0.07: the supervisor's tools (aisuper.TOOLS). Each reads this computer's records only, returns a small dict, and changes nothing;
    the result is scrubbed of every key and token before it leaves (engine.scrub)."""
    inp=inp or {}; cl=lambda v,a,b,d: max(a,min(b,int(v if isinstance(v,(int,float)) and not isinstance(v,bool) else d)))
    b_=ACCTS.get('main') or LVB; out=None
    if name=='decision_records':
        days=cl(inp.get('days'),1,14,1); t0=time.time()-days*86400; R_=[]
        for m_ in sorted({time.strftime('%Y-%m',time.gmtime(time.time()-k_*86400)) for k_ in range(days+1)}): R_+=_jl_tail(f'{HOME}/state/decisions/{m_}.jsonl',days*300+50)
        R_=[r_ for r_ in R_ if str(r_.get('bar') or '')>=time.strftime('%Y-%m-%dT%H:%M',time.gmtime(t0))]
        if inp.get('only_problems'): R_=[r_ for r_ in R_ if r_.get('status') not in ('ok','partial') or (r_.get('money_s') or 0)>30 or r_.get('fails')]
        ms_=sorted(float(r_['money_s']) for r_ in R_ if r_.get('money_s') is not None)
        out=dict(n=len(R_),money_p50_s=ms_[len(ms_)//2] if ms_ else None,money_max_s=ms_[-1] if ms_ else None,statuses={s_:sum(1 for r_ in R_ if r_.get('status')==s_) for s_ in {r_.get('status') for r_ in R_}},
                 rows=[dict(bar=r_.get('bar'),status=r_.get('status'),money_s=r_.get('money_s'),slow=sorted((r_.get('stages') or {}).items(),key=lambda z: -float(z[1] or 0))[:3],fails=r_.get('fails') or None,
                            plans={k_:{x_:(v_ or {}).get(x_) for x_ in ('core_target','mode','risk')} for k_,v_ in (r_.get('plans') or {}).items()},code=r_.get('code')) for r_ in R_[-40:]])
    elif name=='orders_life':
        days=cl(inp.get('days'),1,30,3); sl_=str(inp.get('sleeve') or 'all'); t0=time.time()-days*86400
        L_=[r_ for r_ in _jl_tail(f'{b_.dir}/orders_life.jsonl',4000) if float(r_.get('t') or 0)>=t0 and (sl_=='all' or r_.get('sleeve')==sl_)] if b_ else []
        ev_={e_:sum(1 for r_ in L_ if r_.get('ev')==e_) for e_ in ('sent','fill','cancel_req','final')}
        fin_={s_:sum(1 for r_ in L_ if r_.get('ev')=='final' and r_.get('status')==s_) for s_ in ('filled','cancelled','expired','rejected')}
        alt_=[(r_.get('price'),r_.get('alt_px')) for r_ in L_ if r_.get('ev')=='sent' and r_.get('alt_px') and r_.get('price')]
        out=dict(days=days,sleeve=sl_,events=ev_,final=fin_,shadow_quote_diff_bps=round(sum((float(a_)/float(p_)-1)*1e4 for p_,a_ in alt_)/len(alt_),2) if alt_ else None,last=L_[-30:])
    elif name=='cost_report':
        rep_=None
        try: rep_=json.load(open(f'{b_.dir}/cost_report.json',encoding='utf-8')) if b_ else None
        except Exception: pass
        out=dict(report=rep_,text=MKO.text(rep_,fee_hidden=bool(ES('fee_display_min_move',True))) if rep_ else 'אין עדיין דוח',markouts_last=_jl_tail(f'{b_.dir}/markouts.jsonl',20)[-12:] if b_ else [])
    elif name=='account_events':
        k_=str(inp.get('kind') or 'problems'); n_=cl(inp.get('n'),1,80,30); E_=list((b_.st.get('events') or []) if b_ else [])
        sets_=dict(problems=('halt','warn','reject','error','pause','resume','safety'),trades=('fill','order','core','bid','harvest','swing','test'))
        if k_!='all': E_=[e_ for e_ in E_ if e_.get('kind') in sets_.get(k_,())]
        out=dict(kind=k_,events=[dict(t=e_.get('t'),kind=e_.get('kind'),text=PRV.cut(e_.get('text'),240,True)) for e_ in E_[-n_:]],
                 halts=[dict(kind=h_.get('kind'),reason=PRV.cut(h_.get('reason'),160,True),entry_only=h_.get('entry_only')) for h_ in ((b_.st.get('halts') or []) if b_ else [])],
                 pauses=list(((b_.st.get('pauses') or {}) if b_ else {}).keys()),mode=(b_.st.get('mode') if b_ else None))
    elif name=='loop_family':
        k_=str(inp.get('key') or ''); v_=(LOOP.st.get('verdicts') or {}).get(k_)
        if not v_: out=dict(error='אין משפחה כזו',keys=sorted((LOOP.st.get('verdicts') or {}).keys()))
        else:
            s_=LOOP.series(k_); out=dict(key=k_,**{x_:v_.get(x_) for x_ in ('label','verdict','why','days','vs_bench','start','interim','l4','m7','m28','m90','verdict_l3','test')},
                                         last=[[str(i_.date()) if hasattr(i_,'date') else str(i_),round(float(x_),4)] for i_,x_ in list(s_.items())[-10:]] if len(s_) else [])
            if EN('privacy')!='off' and PRVM.real_family(k_) and out['last']: out.update(last=PRVM.index_of(out['last']),last_unit='index, the first day here = 100')      # V0.11 fix round FIND (S2D-D5): the days of a real account are its money
    elif name=='attribution': out=attrib_view() if EN('privacy')=='off' else ATR.named(attrib_view())          # V0.11 fix round FIND (S2D-D5): points and percents, under names that say so
    elif name=='service_health':
        out=dict(slo=(slo_view().get('rows') or [])[-14:],stalls=_jl_tail(f'{HOME}/state/stall.jsonl',20)[-10:],guardian=_jl_tail(f'{HOME}/state/guardian.jsonl',20)[-10:],
                 venue=_jl_tail(f'{HOME}/state/venue_health.jsonl',48)[-24:],heartbeat=(slo_view().get('heartbeat')),jobs=(JOBS.view() if hasattr(JOBS,'view') else None),ops_tasks=ops_view())
    elif name=='data_health':
        seen_={}
        try: seen_=json.load(open(f'{HOME}/data/collect/_seen/_state.json',encoding='utf-8'))
        except Exception: pass
        col_=None
        try: col_=C[0].snapshot() if C[0] is not None else None
        except Exception: pass
        out=dict(onchain=OCK.get('info'),onchain_hold=rjson(OCH_PATH(),{}),funding_gate=dict(list((rjson(f'{HOME}/state/funding_gate.json',{}) or {}).items())[-10:]),
                 collector=col_,revisions={k_:dict(rows=v_.get('rows'),revised=v_.get('revised'),non_pit=v_.get('non_pit')) for k_,v_ in seen_.items()},venue_meta=_jl_tail(f'{HOME}/state/venue_meta.jsonl',5))
    elif name=='trials_register':
        f_=str(inp.get('family') or ''); v_=trials_view(); R_=[r_ for r_ in TRL.rows() if not f_ or r_.get('family')==f_]
        out=dict(n=v_.get('n'),n_all=v_.get('n_all'),families=v_.get('families'),vault_opens=v_.get('vault_opens'),loop_best=v_.get('loop_best'),other_registers=v_.get('other_registers'),rows=R_[-40:])
    elif name=='log_search':
        pat_=str(inp.get('pattern') or '')[:80]; n_=cl(inp.get('n'),1,60,30)
        if len(pat_)<2: out=dict(error='טקסט קצר מדי')
        else:
            L_=[]
            for p_ in (f'{HOME}/state/engine.log.1',f'{HOME}/state/engine.log'):
                try:
                    with open(p_,encoding='utf-8',errors='replace') as f_: L_+=[x_.rstrip() for x_ in f_ if pat_ in x_]
                except Exception: pass
            out=dict(pattern=pat_,matches=len(L_),lines=[PRV.cut(x_,300,True) for x_ in L_[-n_:]])          # V0.11 second fix round FIND (S2D-D7): cleaned whole, then cut (every text here)
    elif name=='safety_state':
        sw_=safety_switches_view(); out=dict(changed=sw_.get('changed'),governance=gov_view(),frozen=[x_['key'] for x_ in frozen_view()['items'] if x_['frozen']],overrides=_jl_tail(f'{HOME}/state/overrides.jsonl',30)[-20:])
    elif name=='research_registry': out=ai_tool('research',dict(query=str(inp.get('query') or '')[:120]))
    else: out=dict(error='כלי לא מוכר')
    try: return json.loads(scrub(json.dumps(out,ensure_ascii=False,default=str))) if EN('privacy')=='off' else scrub_ai('tool_'+name,out,name not in ('data_health','trials_register','loop_family','research_registry'))      # V0.11 S2D fix round (X6): what a tool reads from the account's records is cleaned like an account's file
    except Exception: return dict(error='התוצאה לא נקראה')
LOGX={'off':None}
def log_new_problems():
    """V0.07: the engine log's new problem lines since the last look (errors, failures, tracebacks), scrubbed; the first look starts at the end"""
    p_=f'{HOME}/state/engine.log'
    try:
        sz_=os.path.getsize(p_)
        if LOGX['off'] is None or sz_<LOGX['off']: LOGX['off']=max(0,sz_-200000) if LOGX['off'] is None else 0
        with open(p_,'rb') as f_: f_.seek(LOGX['off']); txt_=f_.read().decode('utf-8','replace')
        LOGX['off']=sz_
    except Exception: return []
    keys_=('Traceback','Error','error','failed','FAIL','not answer','timed out','לא ענה','נכשל')
    L_=[x_.strip() for x_ in txt_.splitlines() if any(k_ in x_ for k_ in keys_)]
    seen_=set(); out_=[]
    for x_ in L_:
        k_=x_[20:120]
        if k_ in seen_: continue
        seen_.add(k_); out_.append(x_)
    return [scrub_v1(x_[:300]) if EN('privacy')=='off' else prv_leave('state/engine.log',PRV.cut(x_,300,True)) for x_ in out_[-80:]]
def costs_week_view():
    b_=ACCTS.get('main') or LVB
    if not b_: return dict(ok=False,why='אין חשבון')
    try: rep_=json.load(open(f'{b_.dir}/cost_report.json',encoding='utf-8'))
    except Exception: rep_=None
    return dict(ok=bool(rep_),report=rep_,text=MKO.text(rep_,fee_hidden=bool(ES('fee_display_min_move',True))) if rep_ else 'הדוח הראשון נכתב אחרי היום הראשון עם פקודות',why=None if rep_ else 'עדיין אין דוח')
def attrib_view():
    if not ES('attrib'): return dict(ok=False,off=True,why='הפירוק כבוי בהגדרות (engine_safety.attrib)')
    v_=x28_file('state/attrib.json','attrib') or {}
    return dict(v_,ok=bool(v_.get('ok')),note=v_.get('note') or 'הפירוק מתחיל מהיום שבו V0.05 רצה: צריך שני ימים עם צילום של החשבון בסוף היום.')
def real_index(b_):
    """The real account's value without the money that came in or went out after the loop started (so a deposit is not a gain)."""
    st_=b_.status or {}; eq=st_.get('equity')
    if not eq: return None
    if ES('real_twr'):
        # V0.06: time-weighted (livebot.perf_ratio: each flow at the value just before it). Subtracting the flows (9.9.x) measured the
        # gain on a deposit against a base without it, so the days after a deposit looked better than they were. The index is anchored to
        # the last value already in the loop's ledger, so the switch day has no jump.
        try:
            pr_=b_.perf_ratio(float(eq))
            if pr_ and pr_>0:
                A_=LOOP.st.setdefault('real_twr_anchor',{})
                if b_.name not in A_:
                    L_=(LOOP.st.get('ledger') or {}).get('real' if b_.name=='main' else f'real_{b_.name}') or []
                    A_[b_.name]=(float(L_[-1][1])/pr_) if L_ else float(eq)/pr_
                return float(A_[b_.name])*pr_
        except Exception: log('real twr',traceback.format_exc()[-200:])
    t0=LOOP.st.setdefault('real_t0',{}).setdefault(b_.name,time.time())
    fl=sum(float(f.get('usd') or 0) for f in (b_.st.get('flows') or []) if float(f.get('t') or 0)>t0)
    return float(eq)-fl
SEEDABLE=('v7','hold','v7m','v7m_half','hv_shadow','hv_h','brain')      # 9.9.12: the plain hourly harvest and the continuous brain too
SEEDABLE_V7=('v7v','v7n','v7ns','v7q','v7z','v7s','v6c')        # V0.04: V8 and the V7 control accounts: the same frozen code replayed from 2016 (their verdict at 14 live days, not 56)
def v7_family_hist(f_):
    """V0.04: the daily value of V8 (v7v) or a V7 control account (CTRL) over all history from 2016: the same frozen call the live account
    makes, as the history page and the portfolio study already run it (hist=True: no pinning). For the loop's starting point."""
    m_,pr_,I_,F_=CUR['m'],CUR['pr'],CUR['I'],CUR['F']
    r_=decide_v7vt(m_,pr_,'2016-01-01',I_,F_,hist=True) if f_=='v7v' else decide_v7(m_,pr_,'2016-01-01',I_,F_,hist=True,**CTRL[f_][1])
    v_=r_['days']['value'].astype(float); return v_[np.isfinite(v_.values)&(v_.values>0)]
def loop_seed(pr,r7,day):
    """9.9.11 (track 2): the families whose rule can be replayed on history get the last 365 days before their first live day (loopseed.py,
    loop.Loop.seed). Runs only while a seedable family of the ledger has no seed yet; a seed is never rewritten."""
    if LOOP.rules.get('version')!='L3': return 0
    led_=LOOP.st['ledger']; have_=LOOP.st.get('seed') or {}; want_=[f_ for f_ in led_ if (f_ in SEEDABLE or (f_ in SEEDABLE_V7 and ES('seed_v7_family')) or f_.startswith('hv_shadow_') or f_.startswith('fx_')) and f_ not in have_]
    if not want_: return 0
    t0=time.time(); d=pr['d']; ok_=(d.index+pd.Timedelta(days=1))<=pd.Timestamp.now(tz='UTC'); hv_=None
    if any(f_.startswith('hv_shadow') or f_=='hv_h' for f_ in want_):
        try:
            m_=CUR.get('m'); b5=M.bars(m_.iloc[-385*1440:],'5min'); dt_=d.index+pd.Timedelta(days=1); hp_=pr.get('hv') or dict(HV.DEFAULT_PARAMS)
            lim_=LVB.venue.limits() if (LVB and getattr(LVB,'venue',None)) else None
            hv_=dict(b5=b5,vol_d=pd.Series(pr['vol'].values,index=dt_).dropna(),gate_d=pd.Series(pr['g'].reindex(d.index).ffill().values,index=dt_),params=hp_,fee=harvest_fee(),
                     budget=float(((LVB.st.get('harvest') or {}).get('shadow_budget') if LVB else None) or 100.),min_btc=getattr(lim_,'base_min',None),min_quote=getattr(lim_,'quote_min',None) or 10.,choices=hp_.get('choices'))
        except Exception: log('loop seed harvest inputs',traceback.format_exc()[-300:])
    hh_=None; bh_=None; h1_=BHX.get('h')
    try:
        if 'hv_h' in want_ and h1_ is not None and len(h1_) and hv_: hh_=dict(h=h1_.iloc[-386*24:-1],vol_d=hv_['vol_d'],gate_d=hv_['gate_d'],params=hv_['params'],fee=float(P9.fee)+float(PM.SLIP),choices=hv_.get('choices'))
        if 'brain' in want_ and h1_ is not None and len(h1_): bh_=h1_.iloc[:-1]
    except Exception: log('loop seed hourly inputs',traceback.format_exc()[-300:])
    # 9.9.16: V7 over the WHOLE history for the starting point. The live V7 account (r7) begins at the install day, so on a real install its
    # days were too few for a seed, V7 itself got none, and with no benchmark seed no family had a starting point (found in the export).
    vf_=None
    try: vf_=rt7_frame()
    except Exception: log('loop seed v7 history',traceback.format_exc()[-300:])
    if vf_ is None or len(vf_)<400: vf_=v7_frame(r7)
    if vf_ is not None: vf_=vf_[vf_.index.isin(d.index[ok_])]
    hist_,why_=LSD.build(harvest_h=hh_,brain_h=bh_,v7_days=vf_,close_d=d.close[ok_],v7_frame=vf_,day=day,harvest=hv_)
    for f_ in want_:
        if f_.startswith('hv_shadow_') and 'hv_shadow' in hist_: hist_[f_]=hist_['hv_shadow']
        if f_.startswith('fx_'):                             # 9.9.13: a factory idea's own rule on the daily closes, at the factory's cost
            try:
                i_=fac().st['ideas'].get(f_[3:]); cl_=d.close[ok_].astype(float)
                if i_: hist_[f_]=HNS.run(FAC.TEMPLATES[i_['template']]['fn'](cl_,**i_['params']),cl_).iloc[-380:]
            except Exception: why_[f_]=traceback.format_exc()[-120:]
    for f_ in [x_ for x_ in want_ if x_ in SEEDABLE_V7]:
        try: s_=v7_family_hist(f_); hist_[f_]=s_[s_.index.isin(d.index[ok_])].iloc[-380:]
        except Exception: why_[f_]=traceback.format_exc()[-120:]
    n_=LOOP.seed({f_:hist_[f_] for f_ in want_ if f_ in hist_},day)
    log('loop seed',n_,'families from history',[f_ for f_ in want_ if f_ in hist_],'failed' if why_ else '',why_ or '',round(time.time()-t0,1),'s'); return n_
def hv_book(R_,px):
    """9.9.3 (K3): one account's real harvest sleeve for the envelope's loss limits (loop.hv_limits): its value (cash + open lots at px) and
    the budget put in. V0.11 (B4 fix round): less what a release paid out to the core (livebot.hv_release_cash, live.safety.hv_release_v2:
    the ladder's realized profit, when its budget stays at what its open lots cost), so that payout is a flow, not a day loss or a drawdown.
    With hv_release_v2 off nothing is paid out: V0.10's books."""
    return dict(value=float(R_.get('cash') or 0)+sum(float(l_.get('q') or 0) for l_ in (R_.get('lots') or []))*float(px),budget_in=float(R_.get('budget_in') or 0)-float(R_.get('paid_out') or 0))


def hv_gate_acct():
    """V0.11 stage 1 (H61): the account whose paper ladders the loop records and G1 judges (the main one), and its two H61 modes"""
    b_=ACCTS.get('main') or LVB
    if b_ is None: return None,False,False
    try: _l,bu_,so_=b_._hv_gate_modes()
    except Exception: return b_,False,False
    return b_,bu_,so_
def hv_gate_vals(vals):
    """V0.11 stage 1 (H61-2/3): the main account's paper ladders 'gated', 'buy' and 'soft' as loop families (hv_r3_gated, hv_r3_buy,
    hv_r3_soft), one value a day, only while their switches are on (live.safety.hv_buy_shadow, hv_soft_gate; off: nothing recorded)"""
    b_,bu_,so_=hv_gate_acct()
    if b_ is None or not (bu_ or so_): return 0
    T_=((b_.st.get('harvest') or {}).get('gate') or {}).get('trio') or {}; px_=((b_.last_quote or {}).get('mid')); n_=0
    for v_ in HVG.VARIANTS:
        if not T_.get(v_) or (v_=='buy' and not bu_) or (v_=='soft' and not so_) or not px_: continue
        x_=HVG.ladder_view(T_[v_],px_) or {}
        if x_.get('value'):
            vals[HVG.FAM_KEY[v_]]=float(x_['value']); n_+=1
            try: TRL.add('family','loop',HVG.FAM_KEY[v_],'loop',key=f'family|{HVG.FAM_KEY[v_]}',note=str(LP.FAM[HVG.FAM_KEY[v_]].get('test') or '')[:200])      # fix round: counted once it is recorded
            except Exception: log('trials hv gate',traceback.format_exc()[-200:])
    return n_
def hv_gate_daily(day):
    """V0.11 stage 1 (H61-2/3): rule G1 after the day's verdicts: the standing every day (provisional), and on a fixed evaluation date of the
    loop (rules L4) the verdict of 'buy' and 'soft' against 'gated', each counted in the trial register (family harvest_gate). A verdict
    'the gate costs money' writes a proposal for the owner (loop state hv_gate) and sends it once; nothing is ever applied by the bot."""
    b_,bu_,so_=hv_gate_acct()
    if b_ is None or not (bu_ or so_): return None
    G_=(b_.st.get('harvest') or {}).get('gate') or {}
    r_=HVG.judge_day(LOOP,day,r3_days=G_.get('r3_days'),want=[v_ for v_,on_ in (('buy',bu_),('soft',so_)) if on_],trials=TRL,
                     starts={v_:(x_ or {}).get('started') for v_,x_ in (G_.get('trio') or {}).items()})
    for p_ in r_.get('new') or []:
        try: tg('🌾 קציר טווח, שער המבחן R3 (H61): הצעה לך, לא מופעלת לבד. '+str(p_.get('text'))[:900]+(' '+PRP.G1_NOTE if ES('goal_cards',True) else ''))
        except Exception: log('hv gate notify',traceback.format_exc()[-200:])
    return r_
HVG_GAP={}
def hv_gate_gap(refresh=False):
    """the gap audit's rows of the R3 gate (hv_test_fail, hv_test_would), read once and again after each daily gap report"""
    if refresh or not HVG_GAP:
        try: HVG_GAP.clear(); HVG_GAP.update(HVG.gap_rows(GAP.view(HOME)),read=time.time())
        except Exception: log('hv gate gap',traceback.format_exc()[-200:])
    return dict(HVG_GAP)
G1_NOT='לא ברמת הכספת'
def g1_label(v_):
    """V0.11 stage 2 (S2F; O13 (a), engine_safety.goal_cards): wherever G1 says 'the gate costs money', it also says that this is not vault-grade evidence (its
    check passed a ladder with no edge in 0.148 of the runs of a V7 world, proposals.G1_FALSE). A copy: the loop's own record stays as it was written."""
    if not ES('goal_cards',True): return v_
    v_=json.loads(json.dumps(v_,default=str)); h_=(v_.get('verdict_he') or {}).get('costs')
    if h_: v_['verdict_he']['costs']=f'{h_} ({G1_NOT})'
    for e_ in [v_.get('standing')]+list(v_.get('evals') or []):
        for r_ in ((e_ or {}).get('rows') or {}).values():
            if r_.get('verdict')=='costs': r_['verdict_he']=f"{r_.get('verdict_he') or h_} ({G1_NOT})"
    for p_ in v_.get('proposals') or []: p_['note']=PRP.G1_NOTE
    return v_
def hv_gate_view(b_):
    """V0.11 stage 1 (H61): the engine's part of the harvest panel (in /api/live): G1's standing, its last evaluation and the waiting
    proposals, and the gap audit's rows of the R3 gate. None when every H61 switch of the account is off (the panel of stage 0)."""
    try:
        if b_ is None or not b_._hv_gate_on(): return None
        return dict(g1_label(HVG.view(LOOP.st)),gap=hv_gate_gap(),main=b_.name==((ACCTS.get('main') or LVB).name if (ACCTS.get('main') or LVB) else None))
    except Exception:
        log('hv gate view',traceback.format_exc()[-200:]); return None
def loop_job(pr,r7,px):
    """8.2: one row a day for every family, the verdicts, and on Mondays the decisions (inside the envelope, else proposals)."""
    day=pr['day']; s=snapshot(); vals={}
    for k in ('v7','v7n','v7ns','v7q','v7z','v7v','v7s','v6c','v6','v5','v4','v3','d','s1'):
        a_=s.get(k)
        if isinstance(a_,dict) and a_.get('value'): vals[k]=a_['value']
    vals['hold']=px
    try: vals['brain']=BRN.view()['value']
    except Exception: pass
    try:
        if P9.st['values']: vals['planner']=P9.st['acc']['lessons']['eq']; vals['planner_raw']=P9.st['acc']['raw']['eq']
    except Exception: pass
    try:
        if AIB.st['decisions'] and AIB.st['values']: vals['ai']=AIB.st['values'][-1][1]
        if AIL.st['decisions'] and AIL.st['values']: vals['ai_local']=AIL.st['values'][-1][1]
        for nm_,k_ in (('plain','hv_h'),('gated','hv_h_dir4'),('gated_e','hv_h_dir4e')):
            if (P9.st['hvh'].get(nm_) or {}).get('value'): vals[k_]=P9.st['hvh'][nm_]['value']
        book_refresh()
    except Exception: pass
    hv_lots=[]; capped=False; hv_books={}; REG.note_price(px)
    for n_,b_ in list(ACCTS.items()):
        try:
            h_=(b_.status or {}).get('harvest') or {}; sh_=h_.get('shadow') or {}
            if sh_.get('value'): vals['hv_shadow' if n_=='main' else f'hv_shadow_{n_}']=sh_['value']
            ri=real_index(b_)
            if ri: vals['real' if n_=='main' else f'real_{n_}']=ri
            R_=(b_.st.get('harvest') or {}).get('real') or {}
            hv_lots+=[dict(t=c_.get('t1'),pnl=c_.get('pnl',0)) for c_ in (R_.get('closed') or []) if c_.get('t1')]
            if px and (b_.st.get('harvest') or {}).get('mode') in ('real','paused'):        # 9.9.3 (K3): open lots marked to market, and the sleeve for the envelope limits
                fe_=float(R_.get('fee') or .0025)
                hv_lots+=[dict(open=True,pnl=float(px)*(1-fe_)/(float(l_['ent'])*(1+fe_))-1) for l_ in (R_.get('lots') or []) if l_.get('ent')]
                hv_books[n_]=hv_book(R_,px)
            capped=capped or bool((b_.st.get('harvest') or {}).get('stop_buys'))
        except Exception: log('loop values',traceback.format_exc()[-300:])
    try: hv_gate_vals(vals)                               # V0.11 stage 1 (H61-2/3): the R3 gate's paper ladders (switches on only)
    except Exception: log('loop hv gate',traceback.format_exc()[-300:])
    try:
        st0=LOOP.st.setdefault('v7m_start',day); vf_=v7_frame(r7); ms=LP.margin_short_value(vf_,pd.Timestamp(st0)) if vf_ is not None else None
        if ms is not None and len(ms): vals['v7m']=float(ms.iloc[-1])
        st1=LOOP.st.setdefault('v7m_half_start',day); mh=LP.margin_short_value(vf_,pd.Timestamp(st1),size=.5) if vf_ is not None else None       # 9.2: R6b
        if mh is not None and len(mh): vals['v7m_half']=float(mh.iloc[-1])
    except Exception: log('loop v7m',traceback.format_exc()[-300:])
    try:                                                   # 9.3: the weekly momentum lead (tfengine.py), forward from the first day 9.3 ran
        LOOP.st.setdefault('mom_w_start',day); ld_=lead_now()
        if ld_ and ld_.get('ok') and ld_.get('value'): vals['mom_w']=ld_['value']
    except Exception: log('loop lead',traceback.format_exc()[-300:])
    try:
        m_=CUR.get('m')
        if m_ is not None and len(m_): set_(gaps=TFE.gap_journal(HOME,m_.iloc[-8*1440:]))
    except Exception: log('gap journal',traceback.format_exc()[-300:])
    try:                                                   # 9.9.13 (track 4): every idea of the factory is a family the loop judges against V7 (its own paper ledger, forward)
        if RSF('loop').get('factory_families',True):
            for i_ in list(fac().st['ideas'].values()):
                pv_=(i_.get('paper') or {}).get('value')
                if not pv_ or not (i_.get('paper') or {}).get('last'): continue
                k_='fx_'+str(i_['id']); ok_=i_.get('state') in ('paper','candidate','experiment','proposal')
                LOOP.register(k_,'מפעל: '+str(i_.get('text') or i_['id']),'מפעל היתרונות: '+FAC.STATE_HE.get(i_.get('state'),str(i_.get('state'))),ok_,route='experiment' if ok_ else None); vals[k_]=float(pv_)
    except Exception: log('loop factory families',traceback.format_exc()[-300:])
    exps={}                                                # 9.9.1: the exposure of every family whose holdings are known (board rec 52)
    try:
        for k_ in list(vals):
            a_=S.get(k_) if isinstance(S.get(k_),dict) else None
            if a_ and a_.get('cash') is not None and a_.get('btc') is not None and px:
                lng=float(a_['btc'])*px; sh_=float(a_.get('short_btc') or 0)*px; val_=float(a_['cash'])+lng-sh_
                if val_>0: exps[k_]=(lng-sh_)/val_*100
        tg_=pd.to_numeric(r7['days']['target'],errors='coerce') if r7 is not None and 'target' in r7.get('days',{}) else None
        if tg_ is not None and len(tg_) and 'v7' not in exps: x_=float(tg_.iloc[-1]); exps['v7']=x_*(100 if abs(x_)<=1.0001 else 1)
        sh0=((ACCTS.get('main').status or {}).get('harvest') or {}).get('shadow') if ACCTS.get('main') else None
        if sh0 and sh0.get('value') and sh0.get('btc') is not None and px: exps['hv_shadow']=float(sh0['btc'])*px/float(sh0['value'])*100
    except Exception: log('loop exposures',traceback.format_exc()[-300:])
    LOOP.record(day,vals,exps)
    if ES('attrib'):
        try: attrib_daily(day,px,exps)                    # V0.05: where the real account's money went against V7
        except Exception: log('attrib',traceback.format_exc()[-300:])
    try: consensus_daily(day)                             # 9.9.13 (track 4): the board of the day, and the grades of older days
    except Exception: log('consensus',traceback.format_exc()[-300:])
    try:                                                   # 9.9.18: the arena's meta account and its best account are families of the loop (forward only)
        ao_=arena().out or {}
        if ao_.get('meta'): LOOP.record(day,{'ar_meta':float(ao_['meta']['value'])},{'ar_meta':float(ao_['meta']['pos_now'])*100})
    except Exception: log('loop arena',traceback.format_exc()[-200:])
    try:                                                   # 9.9.20: the allocator over the coin tracks is a family of the loop (forward only, paper)
        ml_=((MTX['m'].st if MTX['m'] is not None else {}).get('live') or {}).get('alloc') or {}
        if ml_: LOOP.record(day,{'mt_alloc':float(np.prod([1+float(v_) for v_ in ml_.values()]))*1000.})
    except Exception: log('loop multi',traceback.format_exc()[-200:])
    try: one_daily(day,px)                                # 9.9.14 (track 4): the one decision, on paper
    except Exception: log('one decision',traceback.format_exc()[-300:])
    try: loop_seed(pr,r7,day)                             # 9.9.11 (track 2): the starting point from history, once per family
    except Exception: log('loop seed',traceback.format_exc()[-300:])
    try:                                                   # 9.2: the allocator in shadow (alloc.py): after the day's rows, weights from the audit's scores, set again on Mondays
        fams_={f_['key']:f_ for f_ in LOOP.view()['families']}; rk_=AUD.rank(fams_,P9.skill(),None)['rows']
        A_=ALC.step(LOOP.st.setdefault('alloc',dict(value=1000.,w={},day=None,hist=[])),LOOP.st['ledger'],day,ALC.weights(rk_),rebalance=pd.Timestamp(day).dayofweek==LP.RULES['week_day'])
        if A_.get('w'): LOOP.record(day,{'alloc':A_['value']})
    except Exception: log('loop alloc',traceback.format_exc()[-300:])
    try: research_daily(LOOP.st.get('verdicts') or {},day)   # 9.9.14: one of the bot's own questions a day
    except Exception: log('research',traceback.format_exc()[-300:])
    try: fmap_track(day,px)
    except Exception: log('future map track',traceback.format_exc()[-300:])
    v=LOOP.evaluate(harvest_lots=hv_lots,harvest_capped=capped,books=hv_books,day=day)
    try: hv_gate_daily(day)                              # V0.11 stage 1 (H61-2/3): rule G1 on the fixed evaluation dates (proposals only)
    except Exception: log('hv gate G1',traceback.format_exc()[-300:])
    try:                                                   # 9.9.13 (track 4): an idea that failed its test but is ahead of V7 forward goes back to the factory's test queue
        for k_,x_ in v.items():
            if k_.startswith('fx_') and x_.get('verdict')=='פספוס לחקירה' and not (fac().st['ideas'].get(k_[3:]) or {}).get('trigger'):
                fac().trigger(k_[3:],'המעגל: '+str(x_.get('why'))[:160]); log('loop -> factory retest',k_)
    except Exception: log('loop factory trigger',traceback.format_exc()[-300:])
    try:                                                   # 9.9.3 (N8): the decay watch, every day, against what each sleeve's test promised
        dec_=LRN.decay_vs_promise(LOOP.series); R99['decay']={LP.FAM.get(k_,{}).get('label',k_):c_ for k_,c_ in dec_.items()}
        was_={k_ for k_,c_ in (LOOP.st.get('decay') or {}).items() if c_.get('alarm')}
        with LOOP.lock:
            LOOP.st['decay']=dec_
            for k_,c_ in dec_.items():
                if k_ in LOOP.st['verdicts']: LOOP.st['verdicts'][k_]['decay']=c_; LOOP.st['verdicts'][k_]['degraded']=bool(c_.get('alarm'))
            LOOP.save()
        for k_,c_ in dec_.items():
            if c_.get('alarm') and k_ not in was_: tg(f"🔻 מעגל: {LP.FAM.get(k_,{}).get('label',k_)} נחלש מול מה שהמבחן שלו הבטיח (CUSUM מעל {c_['h']:g})")
    except Exception: log('loop decay',traceback.format_exc()[-300:])
    try: authority_daily(day)                             # V0.02: the authority (off until the user turns it on)
    except Exception: log('authority',traceback.format_exc()[-300:])
    # 9.9.8: the weekly decision also runs when the bot did not run on its Monday (7 days since the last one, or never), and on any day
    # the envelope's loss limit is breached (9.9.7: Mondays only, so a Tuesday breach was never acted on)
    lw_=LOOP.st.get('last_week'); late_=lw_ is None or (pd.Timestamp(day)-pd.Timestamp(lw_)).days>=7
    br_=bool(((LOOP.st.get('verdicts') or {}).get('hv_real') or {}).get('limits',{}).get('breach')) and bool((LOOP.st.get('envelope') or {}).get('on'))
    if lw_!=day and (pd.Timestamp(day).dayofweek==LP.RULES['week_day'] or late_ or br_): LOOP.decide(bots=ACCTS,day=day)
    if pd.Timestamp(day).dayofweek==LP.RULES['week_day'] and cfgv('reports','weekly',True):      # V0.04: the weekly report (once a week)
        try: weekly_report()
        except Exception: log('weekly report',traceback.format_exc()[-300:])
    try:
        if ANA.due(): ANA.ask(analyst_digest())
    except Exception: log('analyst',traceback.format_exc()[-300:])
    return v
def authority_daily(day):
    """V0.02: once a day, after the loop's verdicts: the authority's freeze check, lowering, released cash, ready lessons and the AI"""
    if not (LOOP.st.get('authority') or {}).get('on'): return []
    auth_sync()
    b_=ACCTS.get('main') or LVB; q_=(b_.last_quote if b_ else None) or {}
    eq_=b_.equity(q_) if b_ and q_ else None; r_=b_.perf_ratio(eq_) if b_ and eq_ is not None else None
    ls_=x28_loop() if cfgv('lessons','on',True) else None
    out_=AUTH.daily({n_:x_ for n_,x_ in ACCTS.items() if x_ is not None},day,ratio=r_,equity=eq_,lessons=ls_,aib=AIB,route_ok=LOOP._route_ok,routes=auth_routes(b_))
    if not isinstance((AUTH.A.get('champion') or {}).get('end'),dict): gov_cancel('authority:follow_off','הסיבה להצעה כבר לא מתקיימת')          # V0.11 stage 2 (S2E second fix round): it leads again: his yes to its end does not wait on (as ai_off's)
    return out_
def loop_exposure(f_):
    """a loop family's last recorded exposure, 0..1, or None"""
    try:
        s_=LOOP.exposure_series(f_); return float(s_.iloc[-1])/100. if len(s_) else None
    except Exception: return None
def auth_harvest(hv_):
    """V0.02: the real harvest takes the gate of an hourly variant the loop calls a candidate (under the authority)"""
    if not hv_ or not (LOOP.st.get('authority') or {}).get('hv_variant'): return hv_
    def dg_(v_):
        pv_=P9.st.get('now') or {}; k_='dir0e' if v_=='hv_h_dir4e' else 'dir0'
        try: return bool(float(pv_['probs'][k_])>=float(pv_['base'][k_])+.02)
        except Exception: return None
    return dict(hv_,gate=AUTH.harvest_gate(hv_.get('gate',True),dg_),gate_variant=(LOOP.st.get('authority') or {}).get('hv_variant'))
def auth_routes(b_):
    """the routes the authority may use for the families that have them: V8's core mode, and a factory idea's small-money experiment"""
    def release_(n_,usd_):                                 # V0.11 stage 2 (S2E fix round): only an approved proposal of the authority (24 hours)
        x_=ACCTS.get(n_); return x_.hv_move_release(usd_,via='authority') if x_ is not None else dict(ok=False,error='אין חשבון')
    def exp_(id_,bud_):
        r_=b_.set_experiment(id_,bud_,20.,LV.EXP_CONFIRM,eligible=[i_['id'] for i_ in fac().eligible()],by='authority')
        if r_.get('ok'): fac().set_experiment(str(id_),bud_,20.,FAC.EXPERIMENT_CONFIRM)
        return r_
    def gates_(on_):                                       # V0.03: the allocator's and the market state's enforcement (allocator.enforce, state.enforce:
        ALLOC.cfg['enforce']=bool(on_); SMC.cfg['enforce']=bool(on_); return dict(ok=True)      # they only shrink or block entries; the executors' alloc_gate/state_exec stay on)
    def mode_(m_):                                         # V0.11 last checks (S2E-E1): not over a click that ended the request while it was applied
        with getattr(b_,'lock',None) or _NoLock(): return b_.set_core_mode(m_,by='authority') if gov_still() else dict(GOV_GONE)
    return dict(core_mode=mode_,core_now=lambda: b_.st.get('core_mode','v7'),experiment=exp_,gates=gates_,release=release_) if b_ else {}
PKGV=PKG.replace('BTC_Bot_Live_v','').replace('.zip','')          # V0.03: the version as text ('0.03')
XPF=f'{HOME}/state/experience_fills.json'
def xp_real_fills():
    """V0.03 (9.0.5): the experience store had forecasts, plans, outcomes and AI decisions, but not the real fills. Each new live fill of
    every account (its cost record: sleeve, side, size, price, fee, whether it rested in the book) is written once, as kind 'real_order'."""
    try: seen_=set(json.load(open(XPF,encoding='utf-8')))
    except Exception: seen_=None
    new_=[]
    for n_,b_ in list(ACCTS.items()):
        for c_ in list((b_.st.get('costs') or [])):
            if c_.get('mode')!='live' or not c_.get('cid'): continue
            k_=f"{n_}:{c_['cid']}:{c_.get('t')}"
            if seen_ is None: new_.append(k_); continue          # the first run: only mark
            if k_ in seen_: continue
            P9.xp('real_order',account=n_,sleeve=c_.get('sleeve'),side=c_.get('side'),qty=c_.get('qty'),px=c_.get('px'),fee=c_.get('fee'),fee_rate=c_.get('fee_rate'),
                  rest=c_.get('rest'),fee_verified=c_.get('fee_verified'),cid=c_.get('cid'),at=c_.get('t')); new_.append(k_)
    if seen_ is None: wjson(XPF,sorted(new_)[-2000:]); return 0          # the first run marks what is there (no flood of old fills)
    if new_: wjson(XPF,sorted(seen_|set(new_))[-2000:])
    return len(new_)
def basepoint_extra():
    """V0.03: what only the running engine knows, for the baseline point: the rating, the registry, the real account"""
    out_={}
    try:
        g_=goal_view(); out_['rating']=dict(total=g_.get('total'),real=g_.get('real'),infra=g_.get('infra'),areas={k_:(v_ or {}).get('score') for k_,v_ in (g_.get('areas') or {}).items()})
    except Exception: pass
    try:
        s_=REG.summary(); out_['research']=dict(passed=s_.get('passed_now_ids',s_.get('passed_ids')),bad=s_.get('bad'))
    except Exception: pass
    try:
        b_=ACCTS.get('main') or LVB; q_=(b_.last_quote if b_ else None) or {}
        if b_: out_['equity']=round(float(b_.equity(q_)),4) if q_ else None; out_['fee']={k_:v_ for k_,v_ in (b_.fee_model() or {}).items() if k_ in ('rate','maker','taker','source','observed')}
    except Exception: pass
    out_['continued']=CONTINUED; return out_
def basepoint_job(force=False):
    try:
        d_=BPT.write(HOME,PKGV,basepoint_extra(),once_per_version=not force)
        if d_: log('basepoint written',PKGV,d_.get('loop_max_days'),'loop days'); return d_
    except Exception: log('basepoint',traceback.format_exc()[-300:])
    return None
# V0.11 stage 1 (FB-3, engine_safety.views_cached, default on). Field report A2: the unified snapshot could not collect /api/audit and
# /api/basepoint, and /api/audit did not answer within 45 s. Both computed everything inside the HTTP request, beside the money path on a
# 4 GB PC: the audit runs the loop's view, the skill table, the capture over the whole loop ledger, the scales, the registry and a what-if
# of every order against the minute history; the baseline point reads every line of every decision record since the install
# (basepoint.coverage over state/decisions/*.jsonl) and computes the rating (goal_view). The collectors give a view 30 s. Now each view
# answers at once from its last saved result (state/views/<name>.json, with when it was made and how long it took) and a job computes it
# again in the background when it is older than its age limit; before the first result exists the view says so (building, with the
# reason), and the unified snapshot records that reason (unified.reasons). The weekly report and the AI brain's context still compute
# them in their own jobs. Off: stage 0 (computed in the request).
HEAVY={'audit':('audit_now',900),'basepoint':('basepoint_now',3600)}
HVW={'busy':{},'err':{},'wait':{},'done':{}}; HVL=threading.Lock()
def heavy_path(name): return f'{HOME}/state/views/{name}.json'
def heavy_refresh(name):
    t0_=time.time()
    try:
        o_=jclean(globals()[HEAVY[name][0]]()); os.makedirs(os.path.dirname(heavy_path(name)),exist_ok=True)
        AIO.write_json(heavy_path(name),dict(view=o_,made=time.time(),secs=round(time.time()-t0_,2),version=PKG),fsync=False,allow_nan=False,default=str); HVW['err'].pop(name,None)
    except Exception as e_: HVW['err'][name]=f'{type(e_).__name__}: {e_}'[:200]; log('view',name,traceback.format_exc()[-300:])
    finally: HVW['done'][name]=time.time(); HVW['busy'].pop(name,None)
    return True
def heavy_job(name):
    """the refresh through the heavy-job manager; when it did not run (jobs.full_size postpones a job until there is memory for it at full
    size, tries=0 so it is not queued) the view says so, and the next request tries again after a minute"""
    r_=None
    try: r_=JOBS.run('view_'+name,heavy_refresh,name,wait=0,tries=0,exclusive=False)
    finally:
        if r_ is not True:
            j_=(getattr(JOBS,'jobs',None) or {}).get('view_'+name) or {}; HVW['wait'][name]=dict(t=time.time(),why=str(j_.get('last_how') or '')[:200]); HVW['busy'].pop(name,None)
        else: HVW['wait'].pop(name,None)
def heavy_view(name):
    """a heavy view from its saved result; a job refreshes it when it is older than its limit (one at a time, a stuck one retried after 10
    minutes). V0.11 stage 1 (FB-3 fix round): a saved file that is not readable as a result (its 'made' not a number) is built again; a
    'made' in the future (the clock moved back) counts as old; the check-and-start is atomic (one job for many first requests); with no
    saved result (a refresh that ended after this request read the file counts: no second job), a computation that failed answers as an error with its text ({'error': ...}, as stage 0 answered, so the unified snapshot
    counts it missing) and one that waits for memory says so, instead of 'refresh in a minute'."""
    fn_,max_s_=HEAVY[name]
    if not ES('views_cached'): return globals()[fn_]()
    t_req_=time.time()
    try: d_=json.load(open(heavy_path(name),encoding='utf-8'))
    except Exception: d_=None
    try: made_=float(d_.get('made')) if isinstance(d_,dict) and isinstance(d_.get('view'),dict) else None
    except (TypeError,ValueError): made_=None
    ok_=made_ is not None and math.isfinite(made_); age_=time.time()-made_ if ok_ else None
    with HVL:
        b0_=HVW['busy'].get(name); w_=HVW['wait'].get(name)
        if (not ok_ or age_>max_s_ or age_<-60) and (b0_ is None or time.time()-b0_>600) and (w_ is None or time.time()-w_['t']>60) and HVW['done'].get(name,0)<t_req_:
            HVW['busy'][name]=time.time(); threading.Thread(target=heavy_job,args=(name,),name='job_view_'+name,daemon=True).start()
    if not ok_:
        e_=HVW['err'].get(name); w_=HVW['wait'].get(name)
        if e_: return dict(error=f'{e_} (התצוגה הכבדה נכשלה בחישוב ברקע ועוד אין לה תוצאה שמורה'+('; ניסיון חוזר רץ עכשיו)' if name in HVW['busy'] else '; הבקשה הבאה מנסה שוב)'))
        if w_ and name not in HVW['busy']: return dict(ok=False,building=True,why=f'החישוב של התצוגה ממתין לזיכרון פנוי ({w_.get("why") or "מנהל העבודות הכבדות דחה אותו"}); הבקשה הבאה אחרי דקה מנסה שוב. התוצאה תישמר ב-state/views/{name}.json')
        return dict(ok=False,building=True,why=f'התצוגה נבנית ברקע (עבודה כבדה; התוצאה נשמרת ב-state/views/{name}.json): רענן בעוד דקה')
    o_=dict(d_['view']); o_['cached']=dict(made=time.strftime('%Y-%m-%d %H:%M:%S',time.gmtime(made_)),age_s=round(age_),secs=d_.get('secs'),refreshing=name in HVW['busy'],error=HVW['err'].get(name)); return o_
def basepoint_view():
    """V0.03: the baseline points and what changed since. V0.11 stage 1 (FB-3): answered from its saved result (heavy_view)."""
    return heavy_view('basepoint')
def basepoint_now():
    now_=BPT.build(HOME,PKGV,basepoint_extra())
    return dict(ok=True,points=[dict(file=p_.get('_file'),version=p_.get('version'),day=p_.get('day'),loop_max_days=p_.get('loop_max_days'),rating=p_.get('rating'),coverage=p_.get('coverage')) for p_ in BPT.points(HOME)],
                since=BPT.since(HOME,now_),now=dict(coverage=now_.get('coverage'),loop_max_days=now_.get('loop_max_days'),rating=now_.get('rating'),live=now_.get('live')))
def lineage_view():
    try: cand_=[dict(idx=x_['idx'],name=x_['name'],version=x_['version'],last_active=x_.get('last_active')) for x_ in UPG.continue_candidates(HOME)]
    except Exception: cand_=[]
    cont_=None
    try: cont_=json.load(open(f'{HOME}/state/continued.json',encoding='utf-8'))
    except Exception: pass
    return dict(LIN.view(HOME),continued=cont_ or CONTINUED,last_run=LINEAGE,candidates=cand_,auto=UPG.continue_on(HOME) or sys.platform=='win32')
def verdicts_view(now=None):
    """V0.04: how far each piece of evidence is from its verdict: every loop family (live days, the days it needs: 14 with a starting point
    from history, else its own minimum; the provisional t against V7) and every part of the board (independent graded cases, the 30 it
    needs, its t against the bar). An estimate of the day of the verdict assumes one more day of evidence each day."""
    now_=pd.Timestamp(now or time.time(),unit='s',tz='UTC').normalize(); R_=LOOP.rules; fam_=[]
    for f_,v_ in (LOOP.st.get('verdicts') or {}).items():
        st_=v_.get('start') or {}; seeded_=bool(st_)
        have_=int(st_.get('live_days') or 0) if seeded_ else int(v_.get('days') or 0)
        need_=int(R_.get('live_min',14)) if seeded_ else int(max(R_.get('min_days',56),(LOOP.meta(f_) or {}).get('min_days',R_.get('min_days',56))))
        tt_=((v_.get('vs_bench') or {}).get('t')) if v_.get('vs_bench') else (v_.get('interim') or {}).get('t')
        left_=max(0,need_-have_)
        fam_.append(dict(f=f_,label=v_.get('label') or f_,verdict=v_.get('verdict'),days=have_,need=need_,left=left_,seeded=seeded_,t=tt_,seed_t=st_.get('t'),
                         due=None if v_.get('verdict') in ('מדד',) else str((now_+pd.Timedelta(days=left_)).date())))
    fam_.sort(key=lambda x_: (x_['verdict']=='מדד',x_['left'],x_['f']))
    src_=[]
    try:
        A_=CNS.alive(consensus_log().read())
        for k_,r_ in A_['rows'].items():
            src_.append(dict(r_,days_left=None if not r_['need'] else int(r_['need'])))
        src_.sort(key=lambda x_: (not x_['alive'],x_['need'],-(x_['t'] or -99)))
    except Exception: A_={}
    return dict(ok=True,families=fam_,sources=src_,board_bar=A_.get('bar'),rule_families=f"משפחה עם נקודת פתיחה מההיסטוריה: {R_.get('live_min',14)} ימים חיים; בלעדיה: {R_.get('min_days',56)} ימים או יותר",
                rule_sources=A_.get('rule'),note='כל פסק דין כאן נשען על ימים שנצברים ברצף. מ-V0.03 הם לא נמחקים בהתקנה חדשה.')
WEEKF=f'{HOME}/state/weekly_report.json'
def weekly_report(force=False):
    """V0.04: once a week (Monday, after the loop's day): the real rating and what changed since the baseline point, the families and the
    board's parts closest to a verdict, and what the authority did this week. One message."""
    wk_=time.strftime('%G-W%V',time.gmtime())
    try: last_=json.load(open(WEEKF,encoding='utf-8')).get('week')
    except Exception: last_=None
    if last_==wk_ and not force: return None
    g_=goal_view(); b_=basepoint_now().get('since') or {}; v_=verdicts_view()
    L_=[f"דוח שבועי ({wk_}): הדירוג האמיתי {g_.get('real')} מתוך 10 (תשתית {g_.get('infra')})."]
    if b_.get('ok') and (b_.get('rating_real') or {}).get('was') is not None: L_.append(f"מאז נקודת הבסיס ({b_['base']['day']}): {b_['rating_real']['was']} ← {b_['rating_real']['now']}; ימי הלולאה {b_['loop_max_days']['was']} ← {b_['loop_max_days']['now']}.")
    near_=[x_ for x_ in v_['families'] if x_['verdict']!='מדד'][:4]
    if near_: L_.append('הכי קרובים לפסק דין: '+'; '.join(f"{x_['label']}: {x_['days']} מתוך {x_['need']} ימים"+(f", t={x_['t']}" if x_['t'] is not None else '') for x_ in near_)+'.')
    al_=[x_ for x_ in v_['sources'] if x_.get('alive')]
    L_.append(('מקורות שמנבאים טוב משיעור הבסיס (בזמן אמת): '+', '.join(x_['label'] for x_ in al_)) if al_ else 'עדיין אין מקור שמנבא טוב משיעור הבסיס בזמן אמת.')
    try:
        acts_=[a_ for a_ in (LOOP.st.get('decisions') or []) if a_.get('family')=='authority' and str(a_.get('t') or '')>=time.strftime('%Y-%m-%d',time.gmtime(time.time()-7*86400))]
        L_.append(f"הסמכות השבוע: {len(acts_)} פעולות" + (': '+'; '.join(str(a_.get('text'))[:80] for a_ in acts_[-3:]) if acts_ else '.'))
    except Exception: pass
    try:                                                  # V0.11 stage 2 (S2E second fix round): a lead that ended and waits for the owner: the core can stay under V7 for as long as he does not answer
        L_+=['⏳ מחכה לתשובה שלך. '+x_ for x_ in leads_held()]
    except Exception: log('weekly leads',traceback.format_exc()[-300:])
    try:                                                  # V0.05: where the real account's money went against V7 this week
        at_=ATR.text(attrib_view(),'7')
        if at_: L_.append(at_)
    except Exception: pass
    try:                                                  # V0.05: the size of tomorrow's move (not its direction)
        mg_=((x28_file('state/magnitude.json','magnitude') or {}).get('sources') or {}).get('mag_1d') or {}
        if mg_.get('today'): L_.append(f"תנודתיות צפויה מחר: {mg_['today'].get('pred_pct')}% (החציון {mg_['today'].get('thr_pct')}%); המקור {'חי' if mg_.get('alive') else 'עוד לא חי'}.")
    except Exception: pass
    msg_='\n'.join(L_)
    try: tg(msg_)
    except Exception: pass
    wjson(WEEKF,dict(week=wk_,t=time.strftime('%Y-%m-%d %H:%M'),text=msg_)); return msg_
def control_view():
    """V0.03: the "control" page: every action that used to need a typed phrase, its state now, and the last approvals"""
    S_={}
    def put(k_,fn_):
        try: S_[k_]=fn_()
        except Exception as e_: S_[k_]=dict(error=type(e_).__name__)
    b_=ACCTS.get('main') or LVB; st_=(b_.st if b_ else None) or {}; h_=st_.get('harvest') or {}; H_=st_.get('halts') or []
    # V0.10: the halts are part of the state (after "turn off all real money" or the emergency sale the mode stays live, the trading stops)
    hl_=[dict(kind=x_.get('kind'),reason=str(x_.get('reason'))[:160],entry_only=bool(x_.get('entry_only'))) for x_ in H_]
    gh_=gov_of('harvest_real:'+(b_.name if b_ else 'main')); ga_=gov_of('ai_authority')
    put('live_on',lambda: dict(on=st_.get('mode')=='live',state=st_.get('mode') or 'off',halts=hl_))
    put('harvest_real',lambda: dict(on=h_.get('mode')=='real',state=h_.get('mode') or 'off',budget=h_.get('budget'),pending=(gh_.get('pending') or {}).get('at_s'),last=gh_.get('last'),delay_h=gh_.get('delay_h') if gh_.get('on') else 0,
                                    reserve=(round(b_.hv_reserve(),2) or None) if b_ else None,
                                    # V0.10: a due request that is tried again every minute (gov_tick): why it has not applied yet, and until when
                                    retry=(lambda p_: dict(tries=p_.get('tries'),error=p_.get('last_error'),until_s=p_.get('until_s')) if p_.get('tries') else None)(gh_.get('pending') or {})))
    if ES('swing_truth',True) and b_ is not None and hasattr(b_,'swing_state'):
        # V0.11 stage 1 (FB-6, engine_safety.swing_truth): "on" stays the approval (the button gives and takes it), and the row says what the money
        # path does with it (livebot.swing_state: safety.swing_real AND the approval). Stage 0 showed the approval alone as real money on.
        put('swing',lambda: (lambda g_: dict(on=bool(g_['approved']),real=bool(g_['real']),switch=bool(g_['switch']),paper=bool(g_['paper']),why=g_['he']))(b_.swing_state()))
    else: put('swing',lambda: dict(on=bool((st_.get('swing_ok') or {}).get('on'))))
    put('lab_rule',lambda: dict(on=bool((b_.cfg.get('lab_rules') if b_ else None)),rules=list((b_.cfg.get('lab_rules') or []) if b_ else [])))
    put('experiment',lambda: dict(on=(st_.get('experiment') or {}).get('state')=='on',id=(st_.get('experiment') or {}).get('id')))
    od_=bool(ES('one_down_only',True))
    if od_:          # V0.11 (RISK-1): the one decision's steps above V7 (engine_safety.one_down_only; fix round: off = V0.10's page, no such row)
        go_=gov_of('one_real')
        put('one_real',lambda: dict(on=bool(CNS.approved(one_paper().st.get('route'))),down_only=True,real=one_on_real(),pending=(go_.get('pending') or {}).get('at_s'),last=go_.get('last'),
                                    delay_h=go_.get('delay_h') if go_.get('on') else 0))
    put('envelope',lambda: dict(on=bool((LOOP.st.get('envelope') or {}).get('on'))))
    put('route_accept',lambda: dict(waiting=sum(1 for p_ in (LOOP.st.get('pending') or {}).values() if p_.get('state')=='waiting')))
    put('autonomy',lambda: dict(on=LOOP.level()>0,level=LOOP.level()))
    # V0.10: block = why it cannot be given now (the page says so at once; the server refuses it too, not 24 hours later)
    put('ai_authority',lambda: dict(on=bool((AIB.st.get('authority') or {}).get('on')),pending=(ga_.get('pending') or {}).get('at_s'),last=ga_.get('last'),delay_h=ga_.get('delay_h') if ga_.get('on') else 0,
                                    block=AIB.authority_block(((LOOP.st.get('verdicts') or {}).get('ai') or {}).get('verdict')) if ES('gov_pre_check',True) else None))
    m_=next(iter(MARG.values()),None) if MARG else None
    put('margin_live',lambda: dict(on=bool(m_ and m_.st.get('stage')=='live'),state=(m_.st.get('stage') if m_ else None),exists=bool(m_)))
    put('margin_pre',lambda: dict(on=bool(m_ and (m_.st.get('auto') or {}).get('approved')),exists=bool(m_)))
    put('margin_discover',lambda: dict(done=bool(m_ and m_.st.get('discovery')),exists=bool(m_)))
    put('margin_test',lambda: dict(exists=bool(m_)))
    put('resume',lambda: dict(active=[x_ for x_ in hl_ if x_['kind']!='twin']))     # V0.10: every halt the button lifts (the manual one too), not only balance/unknown
    put('twin',lambda: dict(active=[dict(kind='twin',reason=str(x_.get('reason'))[:160]) for x_ in H_ if x_.get('kind')=='twin']))
    put('risk_reset',lambda: dict(groups={g_:dict(dd_pct=round((float(G_.get('idx') or 1)/float(G_.get('peak') or 1)-1)*100,2),blocked=bool(G_.get('blocked'))) for g_,G_ in (RA.st.get('groups') or {}).items()}))
    put('cancel_foreign',lambda: dict())
    # V0.11 stage 1, batch F4 (FB-16): the account loss stop: its mode (shadow by default, 'on' only by the button), the drop from its best point
    # against V7ns, its limit, and a would-stop (shadow) or a stop ('on') with when and how much
    put('loss_stop',lambda: (lambda L_: dict(on=L_.get('mode')=='on',mode=L_.get('mode'),cum=L_.get('cum'),dd=L_.get('dd'),limit=L_.get('limit'),breached=L_.get('breached'),
                                             pct=L_.get('pct'),since=L_.get('since'),live=st_.get('mode')=='live'))(b_.loss_stop_view() if b_ is not None and hasattr(b_,'loss_stop_view') else {}))
    put('verify_exec',lambda: dict(**{k_:(st_.get('exec_verify') or {}).get(k_) for k_ in ('t','post_only','taker_rate')},post_only_state=(st_.get('order_types') or {}).get('post_only')))
    # V0.11 stage 1 (MB1A, T4): the manifest: approved, or waiting for the owner's approval (after an upgrade, a restore, a change by another path)
    put('manifest',lambda: (lambda M_: dict(pending=(M_.get('pending') or {}).get('diff'),pending_he=ALG.diff_he((M_.get('pending') or {}).get('diff')) or None,would=(M_.get('pending') or {}).get('would'),origin=(M_.get('pending') or {}).get('origin'),
                                            approved_at=M_.get('t'),guard=EN('manifest_guard'),audit=ALG.on(conf.get('enforce'))))(ALG.m_load(HOME)))
    put('continue',lambda: dict(candidates=[dict(idx=x_['idx'],name=x_['name'],folder=x_['folder'],version=x_['version']) for x_ in UPG.continue_candidates(HOME)]))
    put('move_back',lambda: dict(possible=os.path.exists(f'{HOME}/state/continued.json')))
    put('quarantine_keys',lambda: dict(dormant=(TWX.get('res') or {}).get('dormant') or [],twins=(TWX.get('res') or {}).get('twins') or []))
    put('stop_other',lambda: dict(running=[r_['name'] for r_ in ((TWX.get('res') or {}).get('rows') or []) if r_.get('running')]))
    # V0.10: the row shows from when the profit is measured (it showed nothing, before or after the click)
    ts_=lambda x_: time.strftime('%Y-%m-%d %H:%M',time.gmtime(float(x_))) if isinstance(x_,(int,float)) and x_ else None
    put('perf_restart',lambda: dict(last=((LVB.st.get('perf_segments') or [{}])[-1].get('to') if LVB and LVB.st.get('perf_segments') else None),
                                    since=ts_((LVB.st.get('perf_from') or LVB.st.get('started_at')) if LVB else None),start_equity=(LVB.st.get('start_equity') if LVB else None),
                                    restarts=len((LVB.st.get('perf_segments') or []) if LVB else [])))
    put('migrate',lambda: dict())
    put('rules_edit',lambda: dict(mode=MV()['mode'],min_move_pct=MV()['min_move_pct'],pending=len([k_ for k_ in (_gov_load().get('pending') or {}) if str(k_).startswith('rules:')])))      # V0.11 stage 1 (P58)
    # V0.11 stage 2 (S2A): the gate (mode, would-deny counts by code, the n/a checks), the trading state it would assign (a record), the monitors' pages, the phone
    put('gate_states',lambda: dict(gate=(b_.gate_view() if b_ is not None and hasattr(b_,'gate_view') else None),states=(b_.states_view() if b_ is not None and hasattr(b_,'states_view') else None),
                                   monitors=(b_.monitors_view() if b_ is not None and hasattr(b_,'monitors_view') else None),phone=PHONE.view() if 'PHONE' in globals() else None,
                                   collar=(b_.collar_view() if b_ is not None and hasattr(b_,'collar_view') else None),flow=(b_.flow_view() if b_ is not None and hasattr(b_,'flow_view') else None),
                                   headroom=(b_.headroom_view() if b_ is not None and hasattr(b_,'headroom_view') else None),watch=venue_watch_view()))      # V0.11 stage 2 (S2B): B3's records
    # S2A second fix round: the record's own ticket (it clears the record only); while a real stage-0 block is on, the row names that block first
    put('states_ticket',lambda: (lambda V_: dict(wait=V_.get('wait'),block=V_.get('block'),mode=V_.get('mode'),he=V_.get('he')))(b_.states_view() if b_ is not None and hasattr(b_,'states_ticket') else {}))
    # V0.11 stage 2 (S2C): the envelope and the routes' approvals, the stopped sleeves, the harm proposals (their buttons: the page's table)
    def env_row_():
        v_=env_view(getattr(b_,'name','main')) or {}; p_=v_.get('plan') or {}
        # V0.11 S2B third fix round: a sleeve's buy without an approval is held by the gate, so the row's mode is the weakest of the chain (enforce.gate,
        # enforce.gate.envelope, enforce.envelope) with what holds it there; on the core's target enforce.envelope acts alone (core_mode)
        e_=b_._eff('envelope','envelope') if b_ is not None and hasattr(b_,'_eff') else dict(mode=v_.get('mode'),by=[])
        return dict(mode=e_.get('mode'),by=e_.get('by') or [],core_mode=v_.get('mode'),need=v_.get('need') or [],codes=p_.get('codes') or [],why=p_.get('why'),pending=len([k_ for k_ in (_gov_load().get('pending') or {}) if str(k_).startswith('route:')]))
    put('route_approve',env_row_)
    sl_=((st_.get('ctl') or {}).get('sl') or {}); stp_=[LV.SLEEVE_HE.get(k_,k_) for k_,c_ in sl_.items() if (c_ or {}).get('state')=='HALTED']
    put('sleeve_stop',lambda: dict(stopped=stp_)); put('sleeve_restart',lambda: dict(stopped=stp_))
    # V0.11 stage 2 (S2E): the modules moved to shadow, the harvest's money set aside, the open proposals (their buttons: the rules page)
    mv_=lambda: b_.modules_view() if b_ is not None and hasattr(b_,'modules_view') else dict(rows=[],hold={})
    gp_=lambda p_: len([k_ for k_ in (_gov_load().get('pending') or {}) if str(k_).startswith(p_)])
    put('module_shadow',lambda: dict(shadow=[r_['he'] for r_ in mv_()['rows'] if r_['state']=='shadow'])); put('module_real',lambda: dict(shadow=[r_['he'] for r_ in mv_()['rows'] if r_['state']=='shadow'],pending=gp_('module:')))
    put('hv_release',lambda: dict(usd=mv_()['hold'].get('value') or 0.,pending=gp_('hv_release:'))); put('proposal_answer',lambda: dict(waiting=sum(1 for r_ in PRP.build(proposals_facts(),PRP.load(PROPP)) if r_['yes'])))
    put('hold_release',lambda: dict(dq=EN('dq'),held=len(DQX.held()) if EN('dq')!='off' else 0,freeze=EN('slo_freeze'),why=freeze_why()))
    put('harm_answer',lambda: dict(waiting=sum(1 for c_ in ((st_.get('harm') or {}).get('cards') or {}).values() if (c_ or {}).get('state')=='waiting')))
    put('backup_keys',lambda: dict())
    put('account_remove',lambda: dict(accounts=list(ACCTS.keys())))
    put('liquidate',lambda: dict(on=st_.get('mode')=='live',state=st_.get('mode') or 'off',halts=hl_,block=(b_.LIQ_OFF if b_ else 'אין חשבון אמיתי') if (st_.get('mode') or 'off')=='off' and (not b_ or b_.safe('liq_off_refuse',True)) else None))      # V0.10: off = nothing to sell through
    put('harvest_sell_all',lambda: dict(lots=len((h_.get('real') or {}).get('lots') or [])))
    au_=LOOP.st.get('authority') or {}
    ls_=None
    try: ls_=x28_loop().st.get('mode')
    except Exception: pass
    kv_=CNSN.kinds_view()
    if ES('route_last_word',True) and gov_delay_on():          # V0.11 FINB (S2C-B2): what the request will bring into force on the route is said before the click (fresh: consent.js reads it again at the click)
        for k_ in ('one_real','ai_authority'):
            if k_ in (kv_.get('kinds') or {}):
                t_='אישור המסלול שייכנס לתוקף איתו: '+route_he(k_,route_limits(k_,'main')); kv_['kinds'][k_]=dict(kv_['kinds'][k_],what=kv_['kinds'][k_]['what']+'. '+t_,fresh=True)
                if k_ in S_: S_[k_]=dict(S_[k_],route_he=t_)
    if not od_: kv_=dict(kv_,kinds={k_:v_ for k_,v_ in (kv_.get('kinds') or {}).items() if k_!='one_real'})      # V0.11 (RISK-1 fix round): as V0.10's page
    return dict(ok=True,consent=kv_,state=S_,log=CNSN.log_tail(50),authority=dict(on=bool(au_.get('on')),frozen=au_.get('frozen')),lessons_mode=ls_,
                continued=CONTINUED,acct='main' if 'main' in ACCTS else (next(iter(ACCTS),None)),margin=(next(iter(MARG),None) if MARG else None))
def influence_view():
    """V0.02: every part and every loop family, its channel to money, what it does now and what it needs (unified.influence)"""
    fam_={k_:v_ for k_,v_ in LP.FAM.items() if k_ not in getattr(LP,'FAM_OPT',()) or k_ in (LOOP.st.get('ledger') or {})}      # V0.11 H61 fix round: an optional family once recorded
    for f_ in (LOOP.st.get('verdicts') or {}):
        if f_ not in fam_: fam_[f_]=LOOP.meta(f_,dict(label=f_))
    au_=LOOP.st.get('authority')
    if ES('authority_reduce_only',True): au_=dict(au_ or {},reduce_only=True,ai_on=bool((AIB.st.get('authority') or {}).get('on')))      # V0.11 (S0-21): what waits on your approval
    return dict(ok=True,**UNI.influence(fam_,LOOP.st.get('verdicts'),au_,[p_[0] for p_ in LIV.PARTS]+['costs','stamp','candlex']))
def goal_view():
    """V0.02: the rating against the goal, from the facts the bot holds (scorecard.goal_rating); each input on its own, a missing one scores low"""
    x_={}; b_=ACCTS.get('main') or LVB; q_=(b_.last_quote if b_ else None) or {}; vv_=LOOP.st.get('verdicts') or {}
    def put(k_,fn_):
        try: x_[k_]=fn_()
        except Exception: pass
    if b_:
        put('churn',lambda: any(str(k_).startswith('churn_') for k_ in (b_.st.get('warnings') or {})))
        put('fee_measured',lambda: fee_meas_on() and b_.fee_model().get('observed') is not None)
        put('books_ok',lambda: bool((b_.st.get('reconcile') or {}).get('ok',True)))
        put('equity',lambda: b_.equity(q_))
        put('misallocated_usd',lambda: b_.hv_value(q_.get('mid')) if (b_.st.get('harvest') or {}).get('mode')=='real' and LOOP._route_ok('harvest') is not True else 0.)
        put('core_too_small',lambda: (b_.explain(q_) or {}).get('state')=='too_small')
        put('live_days',lambda: int((time.time()-float(b_.st.get('started_at') or time.time()))/86400))
    put('store_ok',lambda: bool((x28_file('state/hist28.json','hist') or {}).get('ok')))
    put('backup_full',lambda: bool(TL.BACKUP_CFG.get('full',True)))
    put('record_days',lambda: len(EXE.recorded_days(f'{HOME}/data/record')) if os.path.isdir(f'{HOME}/data/record') else 0)
    put('registry_bad',lambda: len(REG.summary().get('bad') or []))
    put('super_age_days',lambda: (time.time()-os.path.getmtime(f'{HOME}/state/superaudit.json'))/86400)
    def alive_():                                        # V0.04: the learner's alive frames and the board's alive parts (its own forward record), together
        a_=(x28_l28() or {}).get('alive'); a_=set(a_) if isinstance(a_,(list,tuple,dict)) else set()
        try: x_['board_alive']=CNS.alive(consensus_log().read()); a_|={f'board:{k_}' for k_ in x_['board_alive']['alive']}
        except Exception: pass
        return len(a_)
    put('alive_sources',alive_)
    put('alive_magnitude',lambda: len((x28_file('state/magnitude.json','magnitude') or {}).get('alive') or []) if cfgv('magnitude','on',True) else 0)      # V0.05: size, not direction; at most 2 points
    put('fmap_calibrated',lambda: 'R24' in (lambda s_: s_.get('passed_now_ids',s_.get('passed_ids')) or [])(REG.summary()))
    def jobs_():
        r_=(LVW.view() or {}).get('rows') or []; x_['jobs_total']=len(r_); return sum(1 for z_ in r_ if z_.get('state')=='alive')
    put('jobs_alive',jobs_)
    put('lessons_promoted',lambda: sum(1 for L_ in (x28_loop().st.get('lessons') or {}).values() if L_.get('status')=='promoted'))
    put('loop_candidates',lambda: sum(1 for v_ in vv_.values() if v_.get('verdict')=='מועמד לקידום'))
    def tests_():
        t_=json.load(open(f'{HOME}/app/test_results.json',encoding='utf-8')); x_['tests_failed']=int(t_.get('_failed') or 0); return int(t_.get('_total') or 0)
    put('tests_total',tests_)
    def mut_():
        m_=json.load(open(f'{HOME}/app/mutation_report.json',encoding='utf-8')); x_['mut_caught']=int(m_.get('caught') or 0); return int(m_.get('n') or 0)
    put('mut_n',mut_)
    put('t_vs_v7',lambda: AUT.t_of(vv_.get('real')))
    put('t_vs_v7_raw',lambda: ((vv_.get('real') or {}).get('vs_bench_v7') or {}).get('t'))           # V0.05: against V7 as it is, shown beside the fair one
    put('profit_bench',lambda: (vv_.get('real') or {}).get('bench_of'))
    return dict(SCX.goal_rating(x_),inputs=x_)
def authority_set(action,kind=None,confirm=None):
    auth_sync()
    b_=ACCTS.get('main') or LVB; q_=(b_.last_quote if b_ else None) or {}; ls_=x28_loop() if cfgv('lessons','on',True) else None
    if action=='on': return AUTH.set(True,equity=b_.equity(q_) if b_ and q_ else None,lessons=ls_,aib=AIB)
    if action=='off':
        for k_,p_ in list((_gov_load().get('pending') or {}).items()):          # V0.11 (S0-21): turning the authority off cancels the approvals it waits on
            if k_.startswith('authority:') or (k_=='ai_authority' and _gov_by_auth(p_)): gov_cancel(k_,'הסמכות כובתה')      # B6 fix round: the AI's from its card too
        last_word('main',act='authority_off'); r_=AUTH.set(False,lessons=ls_,aib=AIB)          # V0.11 last checks (S2E-E1): and a waiting approval of the champion's route; the end of the AI's authority has nothing to end once it is off
        if (r_ or {}).get('ok') and not (AIB.st.get('authority') or {}).get('on'): last_word('main',act='ai_off',only=lambda k_,p_: k_=='ai_off')
        return r_
    if action=='release': return AUTH.release()
    if action=='approve' and _auth_asks(): return authority_approve(str(kind or ''),confirm)      # B6 fix round: off = V0.10 (no proposal is approvable)
    return dict(ok=False,error='פעולה לא מוכרת')
def loop_view_auth():
    """/api/loop: the loop's view; V0.11 (S0-21): its authority card says the authority only lowers risk by itself (engine_safety.authority_reduce_only)"""
    v_=LOOP.view()
    if ES('authority_reduce_only',True): v_['authority']=dict(v_.get('authority') or {},reduce_only=True)
    elif 'proposals' in (v_.get('authority') or {}) and not _auth_asks(): v_['authority']={k_:x_ for k_,x_ in v_['authority'].items() if k_!='proposals'}      # B6 fix round: off = V0.10 (none on the card)
    P_=(v_.get('authority') or {}).get('proposals')
    if P_:          # V0.11 FINB (S2C-B2): the route's numbers in the text the click approves
        f_=lambda k_,x_: dict(x_,text=f"{x_.get('text') or ''} · אישור המסלול שייכנס לתוקף איתו: {h_}") if (h_:=auth_route_he(k_)) else x_
        v_['authority']['proposals']={k_:f_(k_,x_) for k_,x_ in P_.items()} if isinstance(P_,dict) else [f_(x_.get('kind'),x_) if isinstance(x_,dict) else x_ for x_ in P_]
    if 'on' in (EN('raise_by_owner'),EN('demote_by_owner')) or 'shadow' in (EN('raise_by_owner'),EN('demote_by_owner')): v_['authority']=dict(v_.get('authority') or {},auto_he=PRP.auto_he(EN('demote_by_owner'),EN('raise_by_owner')))      # V0.11 stage 2 (S2E fix round)
    return v_
def authority_approve(kind,confirm=None,seen=None):
    """V0.11 (S0-21): the user's click on a proposal of the authority (the card on the live, loop and control pages). It raises risk, so it
    takes effect after the governance delay (24 hours, cancellable on the control page; at once when the delay is off) and the authority
    checks it again then (AUTH.apply). The AI's authority is the AI page's own request (the same 24 hours and the same check); B6 fix round:
    approved here it is marked by='authority', so it belongs to the authority (cancelled or turned off with it, not applied while it is frozen).
    With engine_safety.authority_reduce_only off there is no such action (V0.10; authority_set)."""
    P_=((LOOP.st.get('authority') or {}).get('proposals') or {}).get(kind)
    if not P_: return dict(ok=False,error='אין הצעה כזו של הסמכות עכשיו (אולי היא כבר לא בתוקף)')
    if kind=='ai':
        # V0.11 (B6 fix round): approved here it belongs to the authority: by='authority' (turning the authority off cancels it while it waits and
        # turns it off once applied: AUTH.ai_approved, ai_by_authority; not applied while the authority is off or frozen: gov_tick)
        if not _auth_live(): return dict(ok=False,error='הסמכות כבויה או קפואה')
        vd_=((LOOP.st.get('verdicts') or {}).get('ai') or {}).get('verdict')
        if not gov_delay_on():
            r_=AIB.set_authority(True,confirm,vd_) or {}
            if r_.get('ok'): AUTH.ai_approved(); route_click_approval('ai_authority','main')      # V0.11 stage 2 (S2C, M9)
            return r_
        r_=gov_request('ai_authority','מוח AI מקבל סמכות על יעד הליבה',dict(on=True,confirm=confirm,by='authority'),check=lambda: CNSN.ok('ai_authority',confirm),err=consent_err('ai_authority'),pre=lambda: AIB.authority_block(vd_))
        r_['gov']=gov_of('ai_authority'); return r_
    if not CNSN.ok('route_accept',confirm): return dict(ok=False,error=consent_err('route_accept'),need_confirm=True)
    was_=P_.get('dir'); d_=auth_recheck(kind)          # V0.11 stage 2 (S2E second fix round, S2E-R3): the direction of now, for every act whose direction depends on the state; the row is corrected
    P_=((LOOP.st.get('authority') or {}).get('proposals') or {}).get(kind) or P_
    a_=dict(kind=kind,f=P_.get('f'),id=P_.get('id'),**{k_:P_[k_] for k_ in ('dir','step','acct','usd') if P_.get(k_) is not None})
    if kind=='follow_off': a_['next']=lead_after('champion',(AUTH.A.get('champion') or {}).get('v7'))['key']          # V0.11 last checks (S2E-E3): who leads after it, as the row he approves says
    if P_.get('dir')=='lower' or not gov_delay_on():          # V0.11 stage 2 (S2E fix round): his yes to an act that lowers risk holds at once
        r_=authority_apply(kind,a_)
        if (r_ or {}).get('ok'): route_gov_approval('authority:'+str(kind),{})      # V0.11 stage 2 (S2C, M9): the champion's approval
        if (r_ or {}).get('ok'): auth_word(kind)          # V0.11 last checks (S2E-E1): what he approved now is his last word on what waits about the same thing
        return r_
    he_='הסמכות: '+str(P_.get('he') or kind)+(f" ({P_.get('f')})" if P_.get('f') else (f" ({P_.get('id')})" if P_.get('id') else ''))
    r_=gov_request('authority:'+kind,he_,a_,pre=lambda: None if (LOOP.st.get('authority') or {}).get('on') and not (LOOP.st.get('authority') or {}).get('frozen') else 'הסמכות כבויה או קפואה')
    if r_.get('ok') and kind=='follow_off': auth_word(kind)          # V0.11 last checks (S2E-E1): he ends it: a follow, or a step of it, that he approved before does not come after this
    return dir_note(r_,(was_=='lower' or seen is False) and d_=='raise',P_.get('text')) if AUTH.act_dir(kind,a_) is not None else r_
def auth_word(kind):
    """(S2E-E1) an act of the authority that the owner approved: every other request about the same thing (the champion, the core's mode, the gates) ends"""
    S_=set(AUTH_SUBJ.get(str(kind).split(':',1)[0]) or ())-{'core','hold','lesson'}; S_|={'champion'} if kind=='follow_off' else set()
    last_word('main',act='authority_less',only=lambda k_,p_: k_!='authority:'+str(kind) and bool(S_&wait_on(k_,p_)[0]) and (mode_of(k_) is None or mode_of(k_)!=mode_of('authority:'+str(kind))),subj=S_)
def auth_recheck(kind):
    """S2E second fix round (S2E-R3): the direction, now, of a proposal of the authority; its row is corrected (AUTH.recheck). An act with one direction only: the row's own"""
    b_=ACCTS.get('main') or LVB; ls_=None
    if str(kind).startswith('lesson:') and cfgv('lessons','on',True): ls_=x28_loop()
    return AUTH.recheck(kind,lessons=ls_,routes=auth_routes(b_) if b_ else {})
def gov_eased(k_,p_):
    """S2E second fix round (S2E-R3): an approved raise that waits its 24 hours and moves nothing up any more by the state of now (the end of a lead whose level is above V7, a harvest gate or a lesson
    that only tightens now): it is done at once, not when its time comes. Only for the acts whose direction depends on the state, and never when anything about it is not known"""
    try:
        if k_=='ai_off':
            E_=(AIB.st.get('authority') or {}).get('end'); return isinstance(E_,dict) and ai_off_dir(E_.get('v7'))=='lower'
        if not k_.startswith('authority:') or k_.split(':',2)[1] not in ('follow_off','hv_variant','cons_on','lesson') or not (LOOP.st.get('authority') or {}).get('on'): return False
        b_=ACCTS.get('main') or LVB; kd_=k_.split(':',1)[1]; ls_=x28_loop() if kd_.startswith('lesson:') and cfgv('lessons','on',True) else None
        return AUTH.act_dir(kd_,p_.get('args'),lessons=ls_,routes=auth_routes(b_) if b_ else {})=='lower' and (p_.get('args') or {}).get('dir')=='raise'
    except Exception as e_: log('governance','direction',repr(e_)[:160]); return False
def _gov_by_auth(p_):
    """V0.11 (B6 fix round): a waiting AI-authority request made by the approve button on the authority's card (args by='authority', written
    by authority_approve only: the AI page's route builds its own args, so a 'by' in a request's body never gets here)"""
    return ((p_ or {}).get('args') or {}).get('by')=='authority'
def _auth_live():
    """V0.11 (B6 fix round): the authority is on and not frozen (what AUTH.apply checks before an approved proposal)"""
    A_=LOOP.st.get('authority') or {}; return bool(A_.get('on')) and not A_.get('frozen')
def authority_apply(kind,args):
    """V0.11 (S0-21): an approved proposal of the authority, applied now (gov_tick when it comes due), checked again by AUTH.apply"""
    auth_sync(); b_=ACCTS.get('main') or LVB; ls_=x28_loop() if cfgv('lessons','on',True) else None
    d_=AUTH.act_dir(str(kind),args,lessons=ls_,routes=auth_routes(b_) if b_ else {})          # V0.11 stage 2 (S2E second fix round, S2E-R3): the direction of now: a reduction holds in a stopped account too, a raise does not
    if d_ is not None and not (d_=='raise' and (args or {}).get('dir')=='lower'): args=dict(args or {},dir=d_)
    if (args or {}).get('dir')=='raise' and b_ is not None and hasattr(b_,'_hard') and b_._hard(): return dict(ok=False,code='halt',error='המסחר בחשבון עצור, ולכן ההצעה לא הופעלה')      # V0.11 stage 2 (S2E fix round)
    r_=AUTH.apply(kind,args,lessons=ls_,routes=auth_routes(b_) if b_ else {})
    if r_.get('ok') and str(kind).startswith('lesson:'):
        try: x28_extra(force=True)
        except Exception: pass
    return r_
def analyst_view():
    """The built-in analysis (no outside service): where the real account's change came from, who would have been better, decision grades."""
    out=dict(ANA.view())
    b_=ACCTS.get('main') or LVB
    try: out['attribution']=AN.attribution(f'{b_.dir}/equity.csv',b_.st.get('flows'),[dict(t=r_.get('t_final') or r_.get('t'),fee=r_.get('fee_usd') or r_.get('fee')) for r_ in (b_.st.get('orders') or {}).values()]) if b_ else None
    except Exception as e_: out['attribution']=None; out['attribution_error']=str(e_)[:120]
    lv=LOOP.view(); out['rank7']=AN.rank(lv['families'],'m7'); out['rank28']=AN.rank(lv['families'],'m28')
    try:
        ev_=[x for x in ((b_.st.get('events') or []) if b_ else [])]
        mm=CUR.get('m'); 
        def pxa(t,mm=mm):
            if mm is None or not len(mm): return None
            ts=ts_sec(t)
            if ts>mm.index[-1]: return None
            i=mm.index.searchsorted(ts); return float(mm.close.iloc[min(i,len(mm)-1)])
        out['grades']=AN.grade_decisions(ev_,pxa)
    except Exception as e_: out['grades']=None
    try: out['honesty']=PLG.summary(HOME)
    except Exception: out['honesty']=None
    return out
def analyst_digest():
    a=analyst_view(); b_=ACCTS.get('main') or LVB
    res={k:v['verdict'] for k,v in research_verdicts().items()}
    plan=None
    try: plan=dict(core_target=((b_.plan or {}).get('twin') or {}).get('core_target'),core_mode=b_.st.get('core_mode'),harvest_mode=(b_.st.get('harvest') or {}).get('mode')) if b_ else None
    except Exception: pass
    d_=AN.Analyst.digest(a.get('attribution'),a.get('rank28'),a.get('grades'),(a.get('honesty') or None),LOOP.st.get('verdicts'),res,plan)
    if EN('privacy')=='off': return d_
    # V0.11 fix round FIND (S2D-D2): cleaned here, for the daily call, the button and the preview alike: the page shows exactly what is sent. The family table's two percents get names that say so
    d_['families_28d']=[{dict(ret='ret_pct',dd='dd_pct').get(k_,k_):v_ for k_,v_ in r_.items()} for r_ in d_.get('families_28d') or []]
    return scrub_ai('analyst',d_)
def research_verdicts():
    out={}
    for f_ in ('r6r7.json','r8.json','r9.json','r10.json'):
        try: out[f_]=json.load(open(f'{HOME}/research_8.2/{f_}',encoding='utf-8'))
        except Exception: pass
    v={}
    r=out.get('r6r7.json') or {}
    if 'R6 2022+' in r: v['R6']=dict(name='שורט במרג\'ין בעלויות CEX.IO (14ו)',verdict='עבר' if r['R6 2022+']['verdict']['passed'] else 'לא עבר',detail=r['R6 2022+']['verdict'])
    for k_ in [x for x in r if x.startswith('R7')]: v[k_]=dict(name='בקרת ירידה '+k_[3:],verdict='עבר' if r[k_]['verdict']['passed'] else 'לא עבר',detail=r[k_]['verdict'])
    r=out.get('r8.json') or {}
    for k_ in [x for x in r if x.startswith('lock')]: v['R8 '+k_]=dict(name='נעילת רווח במנות הקציר '+k_,verdict='עבר' if r[k_]['verdict']['passed'] else 'לא עבר',detail=r[k_]['verdict'])
    r=(out.get('r9.json') or {}).get('2022+') or {}
    for k_ in [x for x in r if x!='base']: v['R9 '+k_]=dict(name='מימוש חלקי בקצה הטווח '+k_,verdict='עבר' if r[k_].get('passed') else 'לא עבר',detail=dict(ann=r[k_]['ann_vs_base_pct'],t=r[k_]['t']))
    r=out.get('r10.json') or {}
    for k_ in ('1d','7d'):
        if k_ in r: v['R10 '+k_]=dict(name='ניבוי כיוון בלמידת מכונה '+k_,verdict='עבר' if r[k_]['passed'] else 'לא עבר',detail=dict(hit=r[k_]['hit_pct'],base=r[k_]['baseline_pct'],p=r[k_]['p_value']))
    return v
def plan_view():
    """8.2: the plan forward for the main real account (or the one asked for)."""
    b_=ACCTS.get('main') or LVB; pr=CUR.get('pr')
    if pr is None: return {'error':'הנתונים עוד נטענים'}
    d=pr['d']; d=d[(d.index+pd.Timedelta(days=1))<=pd.Timestamp.now(tz='UTC')]
    q=(b_.last_quote if b_ else None) or {}; px=float(q.get('mid') or S.get('price') or d.close.iloc[-1])
    bal=(b_.last_bal if b_ else None) or {}; usd=float(((bal.get('USD') or {}).get('total')) or 0.); btc=float(((bal.get('BTC') or {}).get('total')) or 0.)
    hv=None
    if b_:
        h_=b_.st.get('harvest') or {}; P=(b_.plan or {}).get('harvest') or {}; stt=h_.get('real') if h_.get('mode') in ('real','paused') else h_.get('shadow')
        try: mn=b_.venue.limits().min_usd(px) if b_.venue else 12.5
        except Exception: mn=12.5
        if stt and P.get('vol'): hv=dict(state=stt,vol=P['vol'],params=dict(k=P.get('k',1.),m=P.get('m',2.),widen=P.get('widen',1.)),min_usd=mn,which='אמיתי' if h_.get('mode') in ('real','paused') else 'צל',real=h_.get('mode') in ('real','paused'))
    tw=((b_.plan or {}).get('twin') or {}) if b_ else {}
    core=dict(target=tw.get('core_target'),decision_day=tw.get('decision_day'),mode=b_.st.get('core_mode','v7') if b_ else None,cons_scale=tw.get('cons_scale'))
    out=FP.plan(d,px,dict(usd=usd,btc=btc),hv=hv,core=core); out['harvest_source']=(hv or {}).get('which'); out['account']=(b_.name if b_ else None)
    out['margin']=[dict(name=n_,stage=mb.st.get('stage'),paper=(mb.st.get('paper') or {}).get('now')) for n_,mb in MARG.items()]
    try:                                                   # 9.2: the calendar next to the plan; on a Fed decision day the measured touch rates of such days
        out['events']=dict(now=EVT.now(),upcoming=EVT.upcoming(None,14,UEV.rows)[:8],clock_now=EVT.clock_at(event_clock()))
        if EVT.is_fed_day(out.get('day') or ''): out['fed_levels']=(r9y('R25') or {}).get('fed_days')
    except Exception: log('plan events',traceback.format_exc()[-200:])
    return out
def machine_view():
    v=health_view(); v['supervisor']=SUP.view(); v['profile']=HLT.machine_profile(HOME); return v
def snapshot(hist=False):
    with L: s=dict(S)
    p=s['price']; s['v7']=acct(s.get('v7'),p); s['v7s']=acct(s.get('v7s'),p); s['v7v']=acct(s.get('v7v'),p); s['s1']=acct(s.get('s1'),p); s['v7n']=acct(s.get('v7n'),p); s['v7ns']=acct(s.get('v7ns'),p); s['v7q']=acct(s.get('v7q'),p); s['v7z']=acct(s.get('v7z'),p)
    try:
        pf_=json.load(open(PFF,encoding='utf-8')) if os.path.exists(PFF) else None; vals={k:s[k]['value'] for k in ('v7n','v7v','s1') if isinstance(s.get(k),dict) and s[k].get('value') is not None}
        pv=BR.pf_value(pf_,vals) if p else None
        if pv is not None:
            b_=pf_['baseline']; s['pf']=dict(value=pv,hold=b_['value']*p/b_['price'],bot_pct=pv/b_['value']*100-100,hold_pct=p/b_['price']*100-100,exposure=None,n=None,integrity=0,baseline=b_,weights=pf_['months'][max(pf_['months'])]['weights'],btc_equiv=pv/p,hold_btc=b_['value']/b_['price'])
    except Exception: pass
    s['v6c']=acct(s.get('v6c'),p); s['v6']=acct(s.get('v6'),p); s['v5']=acct(s.get('v5'),p); s['v4']=acct(s.get('v4'),p); s['v3']=acct(s.get('v3'),p); s['d']=acct(s.get('d'),p); s['aware']=A.state
    if C[0] is not None: s['collect']=C[0].snapshot()
    if ES('fee_display_min_move',True):
        try: s['fee_hidden']=True; s['min_move']=dict(mode=MV()['mode'],pct=MV()['min_move_pct'])          # V0.11 stage 1 (P58): the pages show the minimum move, not the fee
        except Exception: pass
    if ES('panels_truth',True):
        try: s['panels']=panel_status()          # V0.11 stage 1 (FB-9): why a panel is empty and when it fills
        except Exception as e_: s['panels']=dict(error=type(e_).__name__)
    s['history']=[]
    if hist and os.path.exists(LOG7):
        try:
            m_=os.path.getmtime(LOG7)
            if m_!=HC['m']: HC['d']=pd.read_csv(LOG7).tail(300).to_dict('records'); HC['m']=m_
            s['history']=HC['d']
        except Exception: pass
    return s
HL=threading.Lock(); HCACHE={}
STARTS=('2012-01-01','2016-01-01','2019-09-10','2022-01-01','2024-01-01')
def valid_start(x):
    # any day from 2012 to a week ago; the fixed list stays as quick choices on the page
    try: t=pd.Timestamp(str(x)[:10])
    except Exception: return '2012-01-01'
    t=max(t,pd.Timestamp('2012-01-01')); t=min(t,pd.Timestamp.now().normalize()-pd.Timedelta(days=7)); return str(t.date())
def hist_get(start):
    start=valid_start(start)
    if not CUR: return None
    key=(start,CUR['day'])
    with HL:
        if key in HCACHE: return HCACHE[key]
        t0=time.time(); m,pr,I_,F=CUR['m'],CUR['pr'],CUR['I'],CUR['F']
        r7=decide_v7(m,pr,start,I_,F,hist=True); r3=decide_v3(m,pr,start,I_)
        # V0.11 stage 1 (FB-1, engine_safety.hist_replay, default on): replay.build exists again (the time machine of 9.9.21 had taken the
        # module's name and the history page raised AttributeError on every open since the 9.9.23 import). Off: stage 0 (the same error).
        if not ES('hist_replay'): raise AttributeError("module 'replay' has no attribute 'build'")
        o=RP.build(W7,r7,r3,pr,I_,start,PARAM['capital'],f'V7 מ-{start}',HOME); o['summary']['built_sec']=round(time.time()-t0,1); o['summary']['data_until']=S.get('data_until'); o['summary']['version']=PKG
        b=json.dumps(jclean(o),ensure_ascii=False,allow_nan=False,default=lambda x:x.item() if hasattr(x,'item') else str(x)).encode(); HCACHE.clear(); HCACHE[key]=b; log(f'history {start} built in {time.time()-t0:.1f}s, {len(b)//1024} KB')
        return b
HALLC={'busy':set(),'err':{}}
HALL_KEYS=[('v7','V7 (ראשי)','ליבת V3, קניית טווח, ריבית ושורט של 50% כשיעד הליבה 25% או פחות'),('v7v','V8 מועמד','V7 עם יעד ליבה שקטן כשהתנודתיות גבוהה, בלי ריבית'),
           ('v7n','V7 בלי ריבית','V7 בלי ריבית על מזומן'),('v7ns','V7 ספוטי','V7 בלי ריבית ובלי שורט: המדד של החשבון האמיתי'),('v7q','V7 ספוטי, רבע קניית טווח','מבחן 4 של V0.06: קניית הטווח ברבע מהגודל, נשפט בצל לפי הירידה'),('v7z','V7 ספוטי בלי קניית טווח','מבחן 4 של V0.06: בלי קניית טווח, נשפט בצל לפי הירידה'),('v7s','V7 בלי קניית טווח','ליבה, ריבית ושורט'),('v6c','V7 בלי טווח ושורט','ליבה וריבית'),('v6','V6','ליבה, קניית טווח וריבית'),
           ('v5','V5','ליבה וקניית טווח שבוחרת הגדרות כל רבעון'),('v4','V4','ליבה וקניית טווח בהגדרה קבועה'),('v3','V3 ליבה','יעד חשיפה יומי של המוח בלבד'),
           ('hv','קציר טווח (מסלול 8.1)','מנות של D לבד, בעמלה של החשבון, בלי ליבה'),('d','D','המנוע הישן: גל ראשי ומנות קציר'),('hold','החזקה','קנייה ביום הראשון והחזקה')]
CANC={}
TF={'1m':('1min',3*1440),'5m':('5min',30*288),'15m':('15min',90*96),'1h':('1h',2*365*24),'4h':('4h',6*365*6),'1d':('1D',20000),'1w':('7D',3000)}
def candles_view(tf='15m',t0=None,t1=None):
    """8.1: OHLCV bars for the charts. Minutes (1m, 5m, 15m) from the recent minute history plus the live minutes not yet merged;
    hours (1h, 4h) from the 5-minute bars of the daily preparation plus the minutes after them; days and weeks from the daily bars.
    Only slices are copied (the PC has 4 GB). Times in seconds, UTC, bar start."""
    if tf not in TF:
        r28_=x28_chart(tf,t0,t1)                                                       # 9.9.24: the 21 new frames come from the full-history store; the 7 keys above are untouched
        if r28_ is not None: return r28_
        tf='15m'
    rule,nmax=TF[tf]; m=CUR.get('m'); I_=CUR.get('I') or {}; pr=CUR.get('pr') or {}
    with LOT: rows=sorted(live.items())[-5000:]
    if m is None and not rows: return dict(tf=tf,t=[],o=[],h=[],l=[],c=[],v=[])
    last_live=rows[-1][0] if rows else 0
    key=(tf,str(t0),str(t1),int(m.index[-1].timestamp()) if m is not None and len(m) else 0,last_live//60)
    if key in CANC: return CANC[key]
    span={'1min':3*86400,'5min':31*86400,'15min':92*86400,'1h':730*86400,'4h':6*365*86400,'1D':None,'7D':None}[rule]
    tt1=float(t1) if t1 not in (None,'') else time.time(); tt0=float(t0) if t0 not in (None,'') else (tt1-span if span else 0)
    T0=pd.Timestamp(max(tt0,0),unit='s',tz='UTC'); cols=['open','high','low','close','volume']; parts=[]; base_end=None
    if rule in ('1h','4h') and I_.get('b5') is not None:
        b5=I_['b5']; a_=b5[b5.index>T0][cols].copy(); a_.index=a_.index-pd.Timedelta(minutes=5); parts.append(a_); base_end=b5.index[-1]
    elif rule in ('1D','7D') and pr.get('d') is not None:
        d_=pr['d']; a_=d_[d_.index>=T0][cols]; parts.append(a_.iloc[:-1] if len(a_) else a_); base_end=d_.index[-1] if len(d_) else None
    if m is not None and len(m):
        lo_=T0 if base_end is None else max(T0,base_end if rule not in ('1D','7D') else base_end)
        parts.append(m[m.index>=lo_][cols])
    if rows:
        d=pd.DataFrame([v for k,v in rows],columns=['timestamp']+cols); d.index=pd.to_datetime(d.pop('timestamp'),unit='s',utc=True); parts.append(d.astype('float64'))
    if not parts: return dict(tf=tf,t=[],o=[],h=[],l=[],c=[],v=[])
    x=pd.concat(parts); x=x[~x.index.duplicated(keep='last')].sort_index(); x=x[x.index<=pd.Timestamp(tt1,unit='s',tz='UTC')]
    b=x.resample(rule,label='left',closed='left').agg({'open':'first','high':'max','low':'min','close':'last','volume':'sum'}).dropna().tail(nmax)
    out=dict(tf=tf,t=[int(i.timestamp()) for i in b.index],o=[round(float(v),2) for v in b.open],h=[round(float(v),2) for v in b.high],l=[round(float(v),2) for v in b.low],c=[round(float(v),2) for v in b.close],v=[round(float(v),4) for v in b.volume])
    if len(CANC)>40: CANC.clear()
    CANC[key]=out; return out
def x28_chart(tf,t0=None,t1=None):
    """9.9.24: the chart's 21 new frames, read from the full-history store (the 7 old chart keys keep their old path). The minutes that
    arrived after the store's last hourly update are folded into the last candles by the same candle-id rule, so the chart is not an
    hour behind. None = not one of the new frames (the caller falls back to 15m, as before)."""
    try:
        n_=TF28.name_of(tf)
        if n_ is None or n_ in TF or not cfgv('hist28','on',True): return None
        S_=x28_store(); emp_=dict(tf=TF28.SAFE[n_],name=n_,he=TF28.HE[n_],t=[],o=[],h=[],l=[],c=[],v=[],src='hist28')
        if S_ is None: return dict(emp_,why='המאגר המלא עוד לא נבנה')
        last_=S_.last_min()
        if last_ is None: return dict(emp_,why='אין דקות במאגר')
        m=CUR.get('m')
        with LOT: rows=sorted(live.items())[-5000:]
        key=('x28',n_,str(t0),str(t1),last_,int(m.index[-1].timestamp()) if m is not None and len(m) else 0,(rows[-1][0] if rows else 0)//60)
        if key in CANC: return CANC[key]
        a_=x28_em(t0); b_=x28_em(t1); R=S_.bars(n_,a_,b_,limit=3000,tail=True)
        T=[int(x)*60 for x in R['t0']]; O=[float(x) for x in R['o']]; H=[float(x) for x in R['h']]; L=[float(x) for x in R['l']]; C=[float(x) for x in R['c']]; V=[float(x)/1e8 for x in R['vs']]
        folded=0
        if t1 in (None,''):
            ex={}
            if m is not None and len(m):
                tl_=m[m.index>pd.Timestamp(last_*60,unit='s',tz='UTC')].tail(4320)
                for i_,r_ in zip(tl_.index,tl_[['open','high','low','close','volume']].values): ex[int(i_.timestamp())//60]=[float(x) for x in r_]
            for k_,v_ in rows:
                if int(k_)//60>last_: ex[int(k_)//60]=[float(x) for x in v_[1:6]]
            if ex:
                ems=np.array(sorted(ex),np.int64); t0s=TF28.bounds(n_,TF28.cid(ems,n_))[0]
                for em_,tb_ in zip(ems.tolist(),np.asarray(t0s).tolist()):
                    o_,h_,l_,c_,v_=ex[em_]; ts_=int(tb_)*60
                    if T and T[-1]==ts_: H[-1]=max(H[-1],h_); L[-1]=min(L[-1],l_); C[-1]=c_; V[-1]+=v_
                    elif not T or ts_>T[-1]: T.append(ts_); O.append(o_); H.append(h_); L.append(l_); C.append(c_); V.append(v_)
                    else: continue
                    folded+=1
        out=dict(tf=TF28.SAFE[n_],name=n_,he=TF28.HE[n_],t=T,o=[round(x,2) for x in O],h=[round(x,2) for x in H],l=[round(x,2) for x in L],c=[round(x,2) for x in C],v=[round(x,4) for x in V],
                 src='hist28',store_to=CDX._iso(last_),folded=folded)
        if len(CANC)>40: CANC.clear()
        CANC[key]=out; return out
    except Exception:
        log('x28 chart',traceback.format_exc()[-300:]); return None
def hist_all_path(start): return f'{HOME}/state/history_all_{start}.json'
def hist_all_build(start):
    """8.1: every paper account's frozen rules run on the same history from the same start with 1,000$, side by side (7.x showed only V7 and V3).
    Built once a day per start in a heavy job and kept on disk."""
    m,pr,I_,F=CUR['m'],CUR['pr'],CUR['I'],CUR['F']; t0=time.time(); S_={}
    def eq_of(r): return r['eq'] if 'eq' in r else r['days'].value
    t_=pr['v5_trips'] if 'v5_trips' in pr else None
    try: S_['v3']=eq_of(decide_v3(m,pr,start,I_))
    except Exception: log('hist all v3',traceback.format_exc()[-200:])
    HLT.research_checkpoint()                                # V0.11 F3 fix round (FB-13): hist_all pauses between the accounts while a money step runs
    for k_,fn in (('v4',lambda: decide_v4(m,pr,start,I_)),('v5',lambda: decide_v5(m,pr,start,I_,F)),
                  ('v6',lambda: W6.simulate(I_,start=start,capital=PARAM['capital'],F=F,trips=(pr['v5_trips'] if EXCH=='binance' else pr.get('v6_trips') or pr.setdefault('v6_trips',W6.replay(W6.Z.Prep(I_,F),EXCH))),rf=W6.load_rf(RFX),exchange=EXCH)),
                  ('v7',lambda: decide_v7(m,pr,start,I_,F,hist=True)),('v7n',lambda: decide_v7(m,pr,start,I_,F,hist=True,no_rf=True)),('v7ns',lambda: decide_v7(m,pr,start,I_,F,hist=True,no_rf=True,short=0.)),('v7q',lambda: decide_v7(m,pr,start,I_,F,hist=True,no_rf=True,short=0.,share=.25)),('v7z',lambda: decide_v7(m,pr,start,I_,F,hist=True,no_rf=True,short=0.,share=0.)),('v7s',lambda: decide_v7(m,pr,start,I_,F,hist=True,share=0.)),
                  ('v6c',lambda: decide_v7(m,pr,start,I_,F,hist=True,share=0.,short=0.)),('v7v',lambda: decide_v7vt(m,pr,start,I_,F,hist=True))):
        HLT.research_checkpoint()
        try: S_[k_]=eq_of(fn())
        except Exception: log('hist all',k_,traceback.format_exc()[-200:])
    HLT.research_checkpoint()
    try:                                                     # the 8.1 range-harvest sleeve alone (frozen D lots, core 0, the whole budget for lots)
        hv=pr.get('hv') or {}; ch=hv.get('choices') or []; b5=I_['b5']; n=len(b5); idx=pr['d'].index; dt_=idx+pd.Timedelta(days=1)
        ks,ms_,ws=[np.full(n,x) for x in (M.DEFAULT[0],M.DEFAULT[1],M.DEFAULT[3])]
        for y,kk,mm,vv,ww in ch:
            c=int(np.searchsorted(b5.index,pd.Timestamp(f'{int(y)}-01-01',tz='UTC'))); ks[c:],ms_[c:],ws[c:]=kk,mm,ww
        vol5=pd.Series(pr['vol'].values,index=dt_).reindex(b5.index,method='ffill').values
        g5=pd.Series(pr['g'].reindex(idx).ffill().fillna(True).values,index=dt_).reindex(b5.index,method='ffill').fillna(True).values.astype(bool)
        day=I_['day']; s0=int(np.searchsorted(b5.index,pd.Timestamp(start,tz='UTC'))); Vd=np.full(n,1e9)
        r=M.unified(b5.high.values,b5.low.values,b5.close.values,b5.volume.values,Vd,vol5,np.zeros(n),I_['newday'],g5,day,s0,n,ks,ms_,ws,20,float(hv.get('fee') or .0025),.0005,.0005,.1,.1,1.,len(idx),PARAM['capital'])
        S_['hv']=pd.Series(r[0],index=idx).dropna()
    except Exception: log('hist all hv',traceback.format_exc()[-300:])
    HLT.research_checkpoint()
    try:
        if start>='2016-01-01':                              # D needs its own daily prep from the start (about a minute); from 2012 it is the original run itself
            prd=prep(m,start); led,_,_=decide(m,prd); dd_=prd['d']
            # D's value from its ledger: cash and BTC replayed day by day at the daily close
            L_=led.copy(); L_['day']=pd.to_datetime(L_.time).dt.floor('D'); cash=PARAM['capital']; btc=0.; v=[]; fee=PARAM['fee']; it=iter(L_.itertuples()); nx=next(it,None)
            for d_ in dd_.index[dd_.index>=pd.Timestamp(start,tz='UTC')]:
                while nx is not None and nx.day<=d_:
                    if nx.side=='BUY': cash-=nx.usd*(1+fee); btc+=nx.btc
                    else: cash+=nx.usd*(1-fee); btc-=nx.btc
                    nx=next(it,None)
                v.append((d_,cash+btc*float(dd_.close.loc[d_])))
            S_['d']=pd.Series([x[1] for x in v],index=[x[0] for x in v])
    except Exception: log('hist all d',traceback.format_exc()[-300:])
    d=pr['d']; c=d.close[d.index>=pd.Timestamp(start,tz='UTC')]; S_['hold']=PARAM['capital']*c/c.iloc[0]*(1-.0025)
    idx=c.index; out=[]
    for k_,lab,desc in HALL_KEYS:
        if k_ not in S_: continue
        q=S_[k_]; q=q[~q.index.duplicated(keep='last')].reindex(idx).ffill(); q=q[q.notna()]
        if len(q)<5: continue
        r=q.pct_change().dropna(); yrs=max((q.index[-1]-q.index[0]).days/365.25,1/365); dd=(q/q.cummax()-1).min()*100
        yr={str(y):round(float(q[q.index.year==y].iloc[-1]/q[q.index.year==y].iloc[0]-1)*100,1) for y in sorted(set(q.index.year)) if (q.index.year==y).sum()>3}
        out.append(dict(key=k_,label=lab,desc=desc,final=round(float(q.iloc[-1]),2),cagr=round(((q.iloc[-1]/q.iloc[0])**(1/yrs)-1)*100,1),max_dd=round(float(dd),1),
                        sharpe=round(float(r.mean()/r.std()*np.sqrt(365)),2) if r.std()>0 else None,years=yr,values=[None if x!=x else round(float(x),2) for x in q.reindex(idx).values]))
    o=dict(start=start,day=CUR['day'],dates=[str(x.date()) for x in idx],accounts=out,built_sec=round(time.time()-t0,1),fee=EXCH,version=PKG,
           notes=['כל חשבון מתחיל ב-1,000$ באותו יום ורץ בקוד הקפוא שלו, בלי שינוי.','קציר טווח: מנות D לבד, בעמלה של החשבון (0.25%), בלי ליבה ובלי ריבית.',
                  'D מ-2012 לא מחושב כאן (ההכנה היומית שלו כבדה); מ-2016 ואילך כן.','ההחזקה: קנייה ביום הראשון בעמלה של 0.25%.'])
    b=json.dumps(jclean(o),ensure_ascii=False,allow_nan=False,default=lambda x:x.item() if hasattr(x,'item') else str(x))
    open(hist_all_path(start)+'.tmp','w',encoding='utf-8').write(b); os.replace(hist_all_path(start)+'.tmp',hist_all_path(start)); log(f'history all {start} built in {time.time()-t0:.1f}s ({len(out)} accounts)')
    return o
def hist_all_get(start):
    start=valid_start(start)
    if not CUR: return dict(building=False,error='הבוט עוד לא סיים להכין את הנתונים')
    try:
        o=json.load(open(hist_all_path(start),encoding='utf-8'))
        if o.get('day')==CUR['day']: return o
    except Exception: o=None
    if start not in HALLC['busy']:
        HALLC['busy'].add(start)
        def job():
            try: hist_all_build(start)
            except Exception as e: HALLC['err'][start]=f'{type(e).__name__}: {e}'[:200]; log('hist all',traceback.format_exc()[-400:])
            finally: HALLC['busy'].discard(start)
        JOBS.thread('hist_all',job,wait=600,tries=3)
    return dict(o or {},building=True,stale=bool(o),error=HALLC['err'].get(start))
def sysinfo():
    with L: s=dict(S)
    files=[]
    for d_ in ('state','data/collect','learn'):
        p_=f'{HOME}/{d_}'
        if os.path.isdir(p_) and AIO.safe_on():
            # V0.11 stage 1 (FB-4, engine_safety.view_tmp_safe): field report A3, FileNotFoundError on state/aware.json.tmp: this listing saw the
            # temporary file of an atomic write (aware.py, every view's save) and asked its size after it was renamed; /api/system failed, and
            # with it the diagnostics, the scorecard and the export. Now temporary names are skipped and a vanished file is stepped over.
            files+=[dict(path=f'{d_}/{f_}',kb=round(sz_/1024,1),age_min=round((time.time()-mt_)/60,1)) for f_,sz_,mt_ in AIO.list_files(p_)]; continue
        if os.path.isdir(p_):
            for f_ in sorted(os.listdir(p_)):
                q_=f'{p_}/{f_}'
                if os.path.isfile(q_): files.append(dict(path=f'{d_}/{f_}',kb=round(os.path.getsize(q_)/1024,1),age_min=round((time.time()-os.path.getmtime(q_))/60,1)))
    th=[t.name for t in threading.enumerate()]
    try: f3_=dict(views=VC.view() if ES('view_cache',True) else None,research_gate=HLT.gate_view(),forecast_cache=dict(FC1['stats'],off=FC1['off']),stream_load=dict(SLD) or None,      # V0.11 F3
                  bar_latency=bar_latency_view() if ES('slo_v2',True) else None,lag=LAGM.view() if ES('slo_v2',True) else None,view_cache_ignored=view_cache_ignored() if ES('view_cache',True) else None,x28_chain=dict(wait=X28C['wait'],waits=X28C['waits'],gave_up=X28C['gave_up']))      # F3 fix round
    except Exception: f3_={}
    return dict(f3_,version=PKG,python=sys.version.split()[0],platform=sys.platform,uptime_h=round((time.time()-STARTED)/3600,2),threads=len(th),phase=s.get('phase'),error=s.get('error'),quality=s.get('quality'),data_until=s.get('data_until'),decision_time=s.get('decision_time'),
                learning=(learning_record()['text'] if ES('learning_one_record',True) else s.get('learning_status')),uptime=OPS.uptime(HOME),reconcile=s.get('reconcile'),keep_awake=KA[0],exchange=EXCH,monthly=MONTHLY,telegram=bool(conf.get('telegram_token') and conf.get('telegram_chat_id')),run=json.load(open(RUN,encoding='utf-8')) if os.path.exists(RUN) else None,selfcheck=s.get('selfcheck'),files=files,log=list(LOGQ)[-200:])
def scrub(t):
    """what leaves this computer (exports, the diagnostics, the AI supervisor's answers): V0.11 S2D (X6): keys, ids, balances and personal
    folders masked (privacy.py), and a text that cannot be scrubbed does not leave; enforce.privacy off: stage 1 (the keys and Telegram)"""
    return PRV.out(t) if EN('privacy')!='off' else scrub_v1(t)
scrub_file=lambda rel_,t_: PRV.file(rel_,t_) if EN('privacy')!='off' else scrub_v1(t_)
def scrub_v1(t):
    for k in ('telegram_token','telegram_chat_id'):
        v=str(conf.get(k) or '')
        if len(v)>3: t=t.replace(v,'***')
    try:                                                     # 7.8: every keys file of every account (spot and margin), not only the main one
        import glob as _g
        for f_ in _g.glob(f'{HOME}/secrets/*.json'):
            try:
                for v in json.load(open(f_,encoding='utf-8')).values():
                    if v and len(str(v))>5: t=t.replace(str(v),'***')
            except Exception: pass
    except Exception: pass
    return t
def scrubber():
    """scrub for a whole export: with enforce.privacy on it also knows, by its path, which file belongs to an account"""
    f_=lambda t_: scrub(t_)
    if EN('privacy')!='off': f_.file=scrub_file; f_.name=PRV.outname; f_.sweep=PRV.sweep; f_.collect=PRV.collect          # V0.11 S2D second fix round: and the last sweep of the whole export
    return f_
def prv_leave(rel_,t_,acct_=True):
    """V0.11 S2D second fix round (X6): one text on its way out by itself, cleaned and swept; a number that only the sweep caught is a line in the log"""
    n_=PRV.n['swept']; t_=PRV.leave(rel_,t_,acct=acct_)
    if PRV.n['swept']>n_: log('privacy sweep',rel_,PRV.n['swept']-n_)
    return t_
def scrub_ai(name_,x_,acct_=True):
    """a value on its way to a cloud AI (the supervisor's file and tools, the brain's facts and tools): cleaned as an account's file (acct_: True; False: a text
    of no account; None: it was cleaned already) and swept. enforce.privacy off: as it is"""
    if EN('privacy')=='off': return x_
    t_=json.dumps(x_,ensure_ascii=False,default=str); u_=prv_leave(f'views/{name_}.json',t_,acct_); return x_ if u_==t_ else json.loads(u_)
def selfcheck_now():
    """one self-check (selfcheck_loop runs it every 10 minutes)"""
    s_=snapshot(); s_['telegram']=bool(conf.get('telegram_token') and conf.get('telegram_chat_id')); s_['uptime']=OPS.uptime(HOME); s_['keep_awake']=KA[0]; s_['clock_offset_s']=clock_offset()
    if ES('learning_one_record',True): s_['learning_rec']=learning_record()      # V0.11 stage 1 (FB-7): the record the system block reads too
    r_=SC.run(HOME,s_,STARTED,**(dict(extra=security_rows()) if EN('security')!='off' else {})); set_(selfcheck=r_); return r_
def selfcheck_loop():
    time.sleep(90)
    while True:
        try: selfcheck_now()
        except Exception: log('selfcheck',traceback.format_exc()[-300:])
        time.sleep(600)
ACC={'v7':(LED7,LOG7,'v7','V7: החשבון הראשי. ליבת V3, קניית טווח שבוחרת הגדרות לבד, ריבית על מזומן פנוי, ושורט של 50% כשיעד הליבה 25% או פחות.'),
     'v6':(LED6,LOG6,'v6','V6: ליבת V3, קניית טווח שבוחרת הגדרות לבד וריבית על מזומן פנוי. בלי שורט.'),
     'v5':(LED5,LOG5,'v5','V5: ליבת V3 וקניית טווח שבוחרת הגדרות לבד כל רבעון.'),
     'v4':(LED4,LOG4,'v4','V4: ליבת V3 וקניית טווח בהגדרה קבועה (נגיעה 30%, יומיים, תנודתיות פי 1.5).'),
     'v3':(LED3,LOG3,'v3','V3 ליבה: יעד חשיפה יומי של המוח, אחרי אישור של 5 ימים. בלי מסלולים נוספים.'),
     'd':(LED,LOG,'value','D: המנוע הישן, קפוא מאז 7.11. גל ראשי ומנות קציר.'),
     'v7s':(f'{HOME}/state/ledger_v7s.csv',LOGC,'v7s','ביקורת: V7 בלי קניית טווח (ליבה, ריבית ושורט). ההפרש מ-V7 הוא תרומת קניית הטווח.'),
     'v6c':(f'{HOME}/state/ledger_v6c.csv',LOGC,'v6c','ביקורת: V7 בלי קניית טווח ובלי שורט (ליבה וריבית). ההפרש מ-v7s הוא תרומת השורט.'),
     'v7n':(f'{HOME}/state/ledger_v7n.csv',LOGN,'v7n','V7 בדיוק, בלי ריבית על מזומן. כך רואים כמה הבוט מרוויח מהמסחר בלבד.'),
     'v7ns':(f'{HOME}/state/ledger_v7ns.csv',LOGNS,'v7ns','V7 בלי ריבית ובלי שורט (V0.06): מה שחשבון ספוט ב-CEX.IO יכול לעשות. המדד של תחום הרווח.'),
     'v7z':(f'{HOME}/state/ledger_v7z.csv',LOGNS,'v7z','V7 ספוטי בלי קניית טווח (V0.06, מבחן 4: עבר לפני הכספת ובכספת, ירידה ו-CVaR נמוכים מהמלא באותה תשואה). נשפט בצל.'),
     'v7q':(f'{HOME}/state/ledger_v7q.csv',LOGNS,'v7q','V7 ספוטי עם קניית טווח ברבע גודל (V0.06, מבחן 4): פחות כסף ממתין בקניית הטווח, יותר בליבה. נשפט בצל לפי הירידה מהשיא.'),
     'v7v':(LEDV,LOGV,'v7v','V8 מועמד (בלי ריבית): V7 עם יעד ליבה שקטן כשהתנודתיות גבוהה (יעד תנודתיות 40%). עבר בדיקה שנקבעה מראש ב-11.11.2026: מ-2022 שארפ 1.23 מול 1.16, ירידה מרבית 28.3% מול 30.0%, ו-93% מהשווי הסופי של V7.'),
     's1':(LEDS1,LOGS1,'s1','תנודות קצרות: קנייה כשהמודל נותן 65% ומעלה, יעד 5% ועצירה 5%, עד 7 ימים. עבר את הכללים שנקבעו מראש (מ-2022: ‏109 עסקאות, ממוצע +0.85% אחרי עלויות, t ‏2.06), אבל שביר.')}
ACH={}
def account(name):
    if name not in ACC: return {'error':'חשבון לא מוכר'}
    led,lg,col,desc=ACC[name]; snap=snapshot(); st=snap.get(name) or {}; HEa={'GAL':'גל','HARVEST':'קציר','BUY':'קנייה','SELL':'מכירה','CORE':'ליבה','BID':'קניית טווח','SHORT':'שורט','SWING':'תנודות'}
    acts=[]; summ=[]; trips=[]
    if os.path.exists(led):
        Ld=pd.read_csv(led,parse_dates=['time']); cum=0.
        for i,x in enumerate(Ld.itertuples(),1):
            if x.track!='SHORT': cum+=x.btc if x.side=='BUY' else -x.btc
            g7=g30=u30=None
            try:
                cl_=CUR['pr']['d'].close; d0=pd.Timestamp(x.time).floor('D'); sg_=1 if x.side=='BUY' else -1
                if x.track=='SHORT': sg_=-sg_
                for h_ in (7,30):
                    j_=cl_.index.searchsorted(d0+pd.Timedelta(days=h_))
                    if j_<len(cl_):
                        pf_=float(cl_.iloc[j_]); rr_=round(sg_*(pf_/x.price-1)*100,2)
                        if h_==7: g7=rr_
                        else: g30=rr_; u30=round(sg_*x.btc*(pf_-x.price),2)
            except Exception: pass
            acts.append(dict(r7=g7,r30=g30,usd30=u30,i=i,time=str(x.time)[:16],track=HEa.get(x.track,x.track),side=HEa[x.side],price=round(float(x.price),2),btc=round(float(x.btc),6),usd=round(float(x.usd),2),maker=bool(x.maker) if 'maker' in Ld.columns else None,cum=round(cum,6)))
        for tr_,g in Ld.groupby('track'):
            b_=g[g.side=='BUY']; s_=g[g.side=='SELL']; summ.append(dict(track=HEa.get(tr_,tr_),buys=len(b_),buy_usd=round(float(b_.usd.sum()),2),sells=len(s_),sell_usd=round(float(s_.usd.sum()),2),net_btc=round(float(b_.btc.sum()-s_.btc.sum()),6)))
        for tr_,op,cl in (('BID','BUY','SELL'),('SHORT','SELL','BUY')):
            a_=None
            for y in Ld[Ld.track==tr_].itertuples():
                if y.side==op: a_=y
                elif a_ is not None:
                    g_=(y.price/a_.price-1) if tr_=='BID' else (a_.price/y.price-1); trips.append(dict(track=HEa[tr_],open=str(a_.time)[:16],entry=round(float(a_.price),2),close=str(y.time)[:16],exit=round(float(y.price),2),hours=round((y.time-a_.time).total_seconds()/3600,1),ret=round(g_*100,2))); a_=None
        trips.sort(key=lambda z:z['open'])
    hist=[]; npt=0
    if os.path.exists(lg):
        try:
            m_=os.path.getmtime(lg)
            if ACH.get(name,(0,))[0]!=m_:
                hd=pd.read_csv(lg,usecols=lambda c_:c_ in ('t',col,'hold','px'))
                if col not in hd.columns: hd=pd.DataFrame(columns=['t',col,'hold'])       # V0.08: a family added later (v7q, v7z) has no column in an older file yet
                if 'hold' not in hd and 'px' in hd and len(hd): v0_=hd[col].dropna(); hd['hold']=(float(v0_.iloc[0])*hd.px/float(hd.px[v0_.index[0]])) if len(v0_) else None   # 7.3: v7n's file has no hold column
                hd=hd[['t',col,'hold']]; k_=max(1,len(hd)//600); ACH[name]=(m_,[dict(t=str(r.t),v=None if r[1]!=r[1] else round(float(r[1]),2),h=None if r.hold!=r.hold else round(float(r.hold),2)) for r in hd.iloc[::k_].itertuples(index=False)],len(hd))
            hist=ACH[name][1]; npt=ACH[name][2]
        except Exception: log('account history',traceback.format_exc()[-300:])
    run_=json.load(open(RUN,encoding='utf-8')) if os.path.exists(RUN) else {}
    o=dict(name=name,desc=desc,version=PKG,start=run_.get('start' if name=='d' else f'{name}_start'),baseline=st.get('baseline'),state={k:v for k,v in st.items() if k not in ('actions','baseline')},actions=acts,summary=summ,trips=trips,history=hist,history_points=npt)
    if name=='v7': o['orders']=snap.get('live_orders') or []; o['days']=snap.get('live_days') or []
    if name=='d': o['open_lots']=snap.get('open_lots') or []; o['closed_lots']=snap.get('closed') or []
    return o
def jclean(o):
    # browsers cannot read NaN or Infinity in JSON: every such number becomes null, at any depth
    if isinstance(o,float): return o if math.isfinite(o) else None
    if isinstance(o,dict): return {k:jclean(v) for k,v in o.items()}
    if isinstance(o,(list,tuple)): return [jclean(v) for v in o]
    if hasattr(o,'item') and not isinstance(o,(str,bytes)):
        try: return jclean(o.item())
        except Exception: return o
    return o
SCC={'t':0,'o':None}; RPT=[None]; ALR=[None]
def account_dates(b_):
    """V0.11 stage 2 (S2F second fix round): from which dates the scorecard's numbers of an account count: since = its days (the account's real start), point = its profit, holding
    and drawdown, when there is a newer starting point (livebot.perf_base)"""
    try:
        if not b_.st.get('started_at'): return {}
        at_,new_=b_.perf_base(); d_=lambda t_: time.strftime('%Y-%m-%d',time.gmtime(float(t_)))
        return dict(since=d_(b_.st['started_at']),**({'point':d_(at_)} if new_ else {}))
    except Exception: return {}
def scorecard_inputs():
    """7.9: everything the scorecard judges, from what the engine already publishes. No key or token is read here."""
    snap=snapshot(); sysi=sysinfo(); accs=[]; mgs=[]
    for a in ACM.list():
        if a['kind']=='spot':
            b_=ACCTS.get(a['name']); st_=(b_.status or {}) if b_ else {}; sx=st_.get('stats') if isinstance(st_.get('stats'),dict) else {}; tot=sx.get('total') or {}
            v100=w_=h_=None
            try:
                if b_ and tot.get('days') and tot.get('equity') and tot.get('start_equity'):
                    # 9.9.4: without deposits and withdrawals (the floors the executor checks use the same ratio, N6); 9.9.3 divided the equity
                    # by the starting value, so moving money to a sub-account read as 'below the halt floor'
                    pr_=b_.perf_ratio(tot['equity']) if hasattr(b_,'perf_ratio') else None
                    v100=(pr_ if pr_ is not None else tot['equity']/tot['start_equity'])*100; cv=b_.curves or {}
                    d0_=b_.expect_days(tot['days']) if hasattr(b_,'expect_days') else tot['days']          # (S2F second fix round: the floors in force, as the executor reads them)
                    h0=LV.floor_at((cv.get('halt') or {}).get('curve'),d0_); w0=LV.floor_at((cv.get('warn') or {}).get('curve'),d0_)
                    h_=None if h0 is None else h0*100; w_=None if w0 is None else w0*100
            except Exception: pass
            accs.append(dict(name=a['name'],label=a['label'],running=b_ is not None,mode=st_.get('mode') or (b_.st.get('mode') if b_ else None),equity=st_.get('equity'),start_equity=st_.get('start_equity'),
                             pnl_pct=tot.get('pnl_pct') if tot.get('pnl_pct') is not None else st_.get('pnl_pct'),hold_pct=tot.get('hold_pct'),divergence_pct=st_.get('divergence_pct'),
                             divergence_alert_pct=(b_.cfg.get('divergence_alert_pct') if b_ else None),max_dd_pct=tot.get('max_dd_pct'),days=tot.get('days'),**account_dates(b_),fills=tot.get('fills'),fees=tot.get('fees'),
                             costs=st_.get('costs'),halts=st_.get('halts'),pauses=st_.get('pauses'),value_per100=v100,warn_floor=w_,halt_floor=h_,dial=b_.dial() if b_ else None))
        else:
            mb=MARG.get(a['name'])
            mgs.append(dict(name=a['name'],label=a['label'],running=mb is not None,stage=(mb.st.get('stage') if mb else None),halted=((mb.st.get('live') or {}).get('halted') if mb else None),
                            paper=((mb.st.get('paper') or {}).get('now') if mb else None),positions=((mb.st.get('live') or {}).get('pos') and [mb.st['live']['pos']] or []) if mb else [],leverage=(mb.cfg.get('leverage') if mb else None)))
    try: pa=[x for x in (perf().get('accounts') or []) if x.get('key') in ('v7','v7n','v7v','s1')]
    except Exception: pa=[]
    try: R_=json.load(open(f'{HOME}/app/research.json',encoding='utf-8'))
    except Exception: R_={}
    try: L_=lab_view()
    except Exception as e: L_={'error':type(e).__name__}
    try: F_=forecasts_view()
    except Exception as e: F_={'error':type(e).__name__}
    try: D_=data_view()
    except Exception as e: D_={'error':type(e).__name__}
    hv=health_view(); mm=hv['memory']
    sysd=dict(error=sysi.get('error'),telegram=bool(conf.get('telegram_token') and conf.get('telegram_chat_id')),mem_mb=mm.get('proc_mb'),free_mb=mm.get('free_mb'),total_mb=mm.get('total_mb'),
              uptime_h=sysi.get('uptime_h'),ws=S.get('ws'),phase=sysi.get('phase'),others=OTHERS['list'],jobs=hv['jobs'],
              not_trading=[dict(label=a_['label'],why=ACCTS[a_['name']].not_trading_reason()) for a_ in ACM.list() if a_['kind']=='spot' and a_['name'] in ACCTS and ACCTS[a_['name']].not_trading_reason()],
              paper_fee=dict(mode=PAPER_FEE_MODE,rate=PFP.get('fm'),config_exchange=EXCH_CFG))
    return dict(version=PKG,price=snap.get('price'),accounts=accs,margins=mgs,paper=pa,lab=L_,forecasts=F_,forecast_now=snap.get('forecast'),data=D_,research=R_,system=sysd),snap
def scorecard_view(fresh=False):
    if not fresh and SCC['o'] is not None and time.time()-SCC['t']<30: return SCC['o']
    inp,snap=scorecard_inputs(); o=SCX.build(inp)
    o['report']=dict(hour=RPT[0].hour if RPT[0] else None,on=bool(RPT[0] and RPT[0].st.get('on',True)),last=(RPT[0].st.get('last_t') if RPT[0] else None),telegram=inp['system']['telegram'])
    o['alerts']=ALR[0].view() if ALR[0] else None
    SCC.update(t=time.time(),o=o,snap=snap,lab_rows=(inp['lab'] or {}).get('rows') or []); return o
def report_extra(snap):
    v7=snap.get('v7') if isinstance(snap.get('v7'),dict) else {}; e=dict(v7=dict(target=v7.get('target'),value=v7.get('value'),bot_pct=v7.get('bot_pct'),hold_pct=v7.get('hold_pct')))
    try:
        m_=CUR.get('m') if CUR else None
        if m_ is not None and len(m_)>1500: e['price_24h_pct']=round((float(m_.close.iloc[-1])/float(m_.close.iloc[-1441])-1)*100,2)
    except Exception: pass
    return e
def report_loop():
    """7.9: every minute: the data alerts (a recording stream silent 10 minutes, a failed verification line) and, once a day at the
    configured UTC hour, the daily report. Both go to Telegram only; without Telegram they are kept on the scorecard page."""
    time.sleep(90)
    while True:
        try:
            now=dt.datetime.now(dt.timezone.utc)
            for m_ in ALR[0].check(data_view(),now):
                log('alert',m_); tg(m_)
                try: A.ev('alert:'+m_[:60],m_,False,0)        # recorded in the event list; Telegram already got it above (major=True would send it twice)
                except Exception: pass
            R_=RPT[0]
            if R_.st.get('on',True) and R_.due(now):
                sl_=SLOX.waiting(kind='security')[:8] if EN('slo')=='off' else []          # V0.11 S2D fix round: without the day's summary the security lines go out here
                o=scorecard_view(fresh=True); t_=R_.make(o,dict(report_extra(SCC.get('snap') or {}),**({'security':[x_[1] for x_ in sl_]} if sl_ else {})),SCC.get('lab_rows'))
                if sl_: t_=TGMsg(t_); t_.on_ok=lambda s_=sl_: SLOX.delivered(rows=s_)
                tg(t_); R_.mark(now,t_); log('daily report',len(t_),'chars','sent' if conf.get('telegram_token') else 'kept (no Telegram)')
        except Exception: log('report loop',traceback.format_exc()[-300:])
        time.sleep(60)
def _r(x,d=2):
    try: return None if x is None else round(float(x),d)
    except Exception: return None
def snap_payload():
    """8.0: one minute of the whole system for the time machine (see snapshots.py)."""
    s=snapshot(); px=s.get('price'); paper={}
    for k in SN.PAPER:
        a=s.get(k)
        if isinstance(a,dict) and a.get('value') is not None: paper[k]={f:_r(a.get(f),8 if f in ('btc','short_btc') else 2) for f in ('value','cash','btc','short_btc','short_entry','target','hold')}
    real={}
    for n,b in list(ACCTS.items()):
        st=b.status or {}; bal=st.get('balances') or {}; u=bal.get('USD') or {}; c=bal.get('BTC') or {}
        real[n]=dict(mode=st.get('mode') or b.st.get('mode'),equity=_r(st.get('equity')),usd=_r(u.get('total'),4),usd_hold=_r(u.get('hold')),btc=_r(c.get('total'),8),btc_hold=_r(c.get('hold'),8),
                     core_target=(b.st.get('core') or {}).get('target'),core_gap=(b.st.get('core') or {}).get('gap_usd'),pnl_pct=st.get('pnl_pct'),net_flows=st.get('net_flows'),
                     fee_rate=(st.get('fee_model') or {}).get('rate'),not_trading=st.get('not_trading'),quote=dict(bid=_r((st.get('quote') or {}).get('bid')),ask=_r((st.get('quote') or {}).get('ask'))),
                     orders=[{k_:o.get(k_) for k_ in ('cid','sleeve','side','type','qty','price','filled','status','stop')} for o in st.get('orders') or [] if not o.get('final')],
                     foreign=[{k_:o.get(k_) for k_ in ('pair','who','side','qty','price','held_usd')} for o in ((st.get('holds') or {}).get('orders') or []) if not o.get('mine')],
                     _events=(st.get('events') or [])[:30])
    margin={n:dict(stage=m.st.get('stage'),equity=_r(((m.st.get('paper') or {}).get('now') or {}).get('equity') if isinstance((m.st.get('paper') or {}).get('now'),dict) else None)) for n,m in list(MARG.items())}
    pl=(LVB.plan or {}) if LVB else {}; tw=pl.get('twin') or {}; bid=tw.get('bid') or {}
    plan=dict(core_target=tw.get('core_target'),decision_day=tw.get('decision_day'),bid_state=bid.get('state'),bid_level=_r(bid.get('level')),swing_p=(pl.get('swing') or {}).get('p'),short=(pl.get('short') or {}).get('window') if isinstance(pl.get('short'),dict) else None)
    rg=((s.get('ranges') or {}).get('1d') or {}); lv=rg.get('levels') or {}
    ranges={'1d':{q:[_r((lv.get(q) or {}).get('low')),_r((lv.get(q) or {}).get('high'))] for q in ('20','50','80') if lv.get(q)},'ref':_r(rg.get('ref')),'start':rg.get('start')}
    aw=s.get('aware') or {}; hz=[dict(h=h.get('h'),p_up=h.get('p_up'),low=_r(h.get('low')),high=_r(h.get('high'))) for h in (aw.get('horizons') or [])[:6]]
    try:
        bdr_=BD.build(s,(LVB.status or {}) if LVB else {},move=mm_board())['rows']; mm_board_rec(bdr_)          # V0.11 stage 1 (P58): the cost gate under the policy
        bd=[[r_['key'],r_['value'],r_['level'],r_['name']] for r_ in bdr_]
    except Exception: bd=[]
    mm=HLT.memory()
    return dict(px=_r(px),ws=S.get('ws'),phase=S.get('phase'),paper=paper,real=real,margin=margin,plan=plan,ranges=ranges,horizons=hz,board=bd,mem=dict(free_mb=mm.get('free_mb'),proc_mb=mm.get('proc_mb')))
def snap_loop():
    hk=0
    while True:
        now=time.time(); time.sleep(60-now%60+1)
        try:
            if S.get('price') is None: continue
            p_=snap_payload(); SNAP.minute(time.time(),p_); TMC.update(last=time.time(),err=None)
            if time.time()>hk: hk=time.time()+6*3600; TMC['house']=SNAP.housekeep()
        except Exception as e: TMC['err']=f'{type(e).__name__}: {e}'[:200]; log('snapshot',traceback.format_exc()[-300:])
def tm_at(t):
    """A moment: from the snapshots (8.0 on), rebuilt before that; with what came next (1h, 4h, 24h) when it is in the past."""
    r=SNAP.at(t)
    if r is None or (r.get('t',0)<t-6*3600): rb=SN.rebuild(HOME,t); r=rb if rb is not None else r
    if r is None: return dict(error='אין נתונים לרגע הזה')
    after=[]
    for h,lbl in ((3600,'שעה'),(4*3600,'4 שעות'),(86400,'יום')):
        if t+h<time.time()-60:
            n_=SNAP.at(t+h)
            if n_ is None or abs(n_['t']-(t+h))>3*3600: n_=SN.rebuild(HOME,t+h)
            if n_: after.append(dict(h=lbl,t=n_.get('t'),px=n_.get('px'),paper={k:(v or {}).get('value') for k,v in (n_.get('paper') or {}).items()},real={k:(v or {}).get('equity') for k,v in (n_.get('real') or {}).items()},source=n_.get('source')))
    rg=(r.get('ranges') or {}).get('1d') or {}
    if rg and t+3600<time.time():
        # did the price touch the day's levels afterwards (from the minute lines of the following 24 hours)?
        px_=[x.get('px') for x in SNAP.range(t,min(t+86400,int(time.time())),kinds=('m',)) if x.get('px')]
        if len(px_)>30:
            lo_,hi_=min(px_),max(px_); r['range_check']=dict(hours=round(len(px_)/60,1),low=lo_,high=hi_,levels=[dict(level=q,low=v[0],high=v[1],touched_low=lo_<=v[0],touched_high=hi_>=v[1]) for q,v in sorted(rg.items(),key=lambda z:z[0])])
    return dict(r,after=after)
def tm_future():
    s_=snap_payload(); px=s_.get('px'); rg=(s_.get('ranges') or {}).get('1d') or {}; out=[]
    for q in ('20','50','80'):
        if q in rg:
            lo,hi=rg[q]; row=dict(level=q,low=lo,high=hi,accounts=[])
            for k,a in (s_.get('paper') or {}).items():
                if a.get('cash') is None: continue
                f_=lambda x: a['cash']+(a.get('btc') or 0)*x+(a.get('short_btc') or 0)*((a.get('short_entry') or x)-x)
                row['accounts'].append(dict(acct=k,kind='נייר',low=_r(f_(lo)),high=_r(f_(hi))))
            for k,a in (s_.get('real') or {}).items():
                if a.get('usd') is None: continue
                v_=lambda x: a['usd']+(a.get('btc') or 0)*x; n_=v_(px) if px else 0          # V0.11 fix round FIND (S2D-D8): the dollars are for the page on this computer, under names that say so; what leaves it holds the percents of the account's value now
                row['accounts'].append(dict(acct=k,kind='אמיתי',low_usd=_r(v_(lo)),high_usd=_r(v_(hi)),low_pct=round(v_(lo)/n_*100,2) if n_ else None,high_pct=round(v_(hi)/n_*100,2) if n_ else None))
            out.append(row)
    pend=[dict(acct=n,**o) for n,a in (s_.get('real') or {}).items() for o in a.get('orders') or []]
    return dict(t=int(time.time()),px=px,ranges=out,horizons=s_.get('horizons'),orders=pend,plan=s_.get('plan'),ladder=(S.get('plan') or {}).get('ladder'),note='רמות מכוילות מ-2022 עד סוף היום: לכל רמה, הסיכוי שהמחיר יגע בה (כך קרה בפועל בעבר, בלי הבטחה). השווי ברמה מחושב לפי היתרות של עכשיו.')
# ---------------- 9.9.24: the full history and the 28 time frames, the measured percents (gross, then the cost, then what is realizable),
# the gap between opportunity and execution, the error loop, the confidence stamp and the unified snapshot. Every heavy step runs
# through JOBS, outside the money path; the money path reads only what x28_extra() already holds in memory. Each section of
# config.json (hist28, costs, measure28, learn28, gap28, lessons, stamp, unified) has "on"; off = the bot of 9.9.23.
X28={'store':None,'loop':None,'extra':None,'extra_t':0.,'hour':None,'day_try':0.,'week_try':0.,'stamp_w':0.,'since':None}
X28L=threading.RLock()
X28_JOBS=('hist28','hist28_build','hist28_verify','measure28','learn28','gap28','lessons28','research28','unified28')
def x28_path(): return HST.path_of(HOME,cfgv('hist28','path',None))
def x28_store():
    """the full-history store (data/hist/btc.sqlite), opened once; None until the file exists"""
    with X28L:
        if X28['store'] is None and os.path.exists(x28_path()): X28['store']=HST.Store(x28_path(),log=lambda *a: log('hist28',*a))
        return X28['store']
def x28_loop():
    """the error loop (lessons.py): one object, its state in state/lessons/lessons.json"""
    with X28L:
        if X28['loop'] is None:
            X28['loop']=LSN.Loop(HOME,cfg={k_:v_ for k_,v_ in (conf.get('lessons') or {}).items() if k_ in LSN.DEF})
            X28['loop'].authority_on=bool((LOOP.st.get('authority') or {}).get('on'))         # V0.02: the authority may promote ready lessons
            X28['loop'].demote_fn=lambda: EN('demote_by_owner'); X28['loop'].note_fn=auto_note      # V0.11 stage 2 (S2E fix round): a lesson that the authority's mode a puts in force
        return X28['loop']
def x28_file(rel,key):
    """a saved summary of one of the parts, read again only when its file changed"""
    p_=f'{HOME}/{rel}'
    try: sg_=(os.path.getmtime(p_),os.path.getsize(p_))
    except OSError: return None
    if X28.get(key+'_sig')!=sg_:
        try: v_=json.load(open(p_,encoding='utf-8')); X28[key]=v_; X28[key+'_sig']=sg_
        except Exception: pass
    return X28.get(key)
def x28_age(rel):
    try: return time.time()-os.path.getmtime(f'{HOME}/{rel}')
    except OSError: return None
def x28_summ(): return x28_file('state/measure/summary.json','summ') if cfgv('measure28','on',True) else None
def x28_l28(): return x28_file('state/learn28/summary.json','l28') if cfgv('learn28','on',True) else None
def x28_realizable(summ):
    """the measured percent of each of the 28 frames at the reference order size, as the plan and the pages read it: p is a number
    only where the proposal passed its bar; why says what was missing where it did not"""
    out=dict(at=summ.get('at'),bar=summ.get('bar'),usd=float(MSR.P0['ref_usd']),headline=summ.get('headline'),frames={})
    for n_ in TF28.NAMES:
        r_=MSR.realizable(summ,n_,MSR.P0['ref_usd']); b_=r_.get('best') or {}; g_=r_.get('gross') or {}; nt_=r_.get('net') or {}
        out['frames'][n_]=dict(he=TF28.HE[n_],p=b_.get('realizable'),kind=b_.get('source'),hit_pct=b_.get('hit_pct'),gross_up_p50=g_.get('up_p50'),cost_pct=nt_.get('cost_pct'),net_up_p50=nt_.get('up_net_p50'),why=r_.get('why'))
    return out
def x28_levels(sleeve):
    """The measured target of a sleeve, for its paper twin: the proposal of measure.py at the sleeve's frame for a buy that is sold by
    a limit p above it. The best one that is alive; else one judged 'interesting' (paper only: this is where its evidence grows).
    None when nothing is at least interesting: 'no measured target' is an answer, and then only the fixed rule runs."""
    try:
        summ=x28_summ(); tf_=STM.SLEEVE_TF.get(sleeve)
        if not summ or not tf_ or not cfgv('measure28','targets',True): return None
        r_=MSR.realizable(summ,tf_,MSR.P0['ref_usd']); it_=[x for x in (r_.get('items') or []) if x.get('source') in ('open','rolling') and x.get('p') and x.get('verdict') in ('חי','מעניין')]
        if not it_: return None
        al_=[x for x in it_ if x.get('realizable') is not None]; b_=max(al_ or it_,key=lambda x: ((x.get('hold') or {}).get('t') or 0))
        br_=b_.get('bear_p90'); br_=abs(float(br_))/100. if br_ is not None else None
        return dict(p=float(b_['p'])/100.,bear=br_,days=TF28.LEN_MIN[tf_]/1440.,tf=tf_,alive=bool(al_),verdict=b_.get('verdict'),hit_pct=b_.get('hit_pct'))
    except Exception: return None
def x28_target_real(sleeve):
    """a measured target reaches real money only when the user promoted its lesson (lessons.py: effect 'target', a click)"""
    try: return (((X28.get('extra') or {}).get('lessons') or {}).get('targets') or {}).get(sleeve) is True
    except Exception: return False
def x28_swing(sw):
    """the swing sleeve's dict of the plan, with the measured target, stop and holding time beside the fixed ones (livebot._swing_levels)"""
    try:
        lv_=x28_levels('swing') if sw else None
        if lv_ and lv_.get('bear'): sw.update(tp_meas=round(lv_['p'],6),sl_meas=round(min(.5,max(.002,lv_['bear'])),6),days_meas=lv_['days'],meas_tf=lv_['tf'],meas_verdict=lv_['verdict'],meas_real=bool(lv_['alive'] and x28_target_real('swing')))
    except Exception: pass
    return sw
def x28_harvest(h):
    """the harvest inputs of the plan, with the measured minimum target beside the rule's own (harvest.Ladder.tmin: never below the rule's floor)"""
    try:
        lv_=x28_levels('harvest') if h else None
        if lv_: h=dict(h,target_min=round(lv_['p'],6),target_tf=lv_['tf'],target_verdict=lv_['verdict'],target_real=bool(lv_['alive'] and x28_target_real('harvest')))
    except Exception: pass
    return h
def x28_mult():
    """the consensus weights a promoted lesson changes (lessons.py: effect 'weight_mult'); None = the weights of 9.9.23, bit for bit"""
    try: return (((X28.get('extra') or {}).get('lessons') or {}).get('weights') or None) or None
    except Exception: return None
X28_SLV=('bid','swing','harvest','lab')        # V0.11 (S0-15): the sleeves a failed lessons part blocks (never the core: V7's own route)
def x28_lessons_failed(why):
    """V0.11 (S0-15): the lessons part of the plan when the error loop could not be read: new entries of the sleeves other than the core are
    blocked (one block per sleeve, never '*', so V7's core is never touched), nothing is made bigger or lifted (no size, relax, weights or
    targets). The executor shows it as code lessons_error; the user's override 'lessons' lifts it, like any lesson."""
    w_='מעגל הטעויות לא נקרא ('+str(why or '').strip()[:100]+'): אין כניסות חדשות במסלולים שאינם הליבה'
    return dict(mode='failed',enforce=True,failed=True,blocks=[dict(id='lessons_error',sleeve=s_,why=w_) for s_ in X28_SLV],size={},min_edge={},relax=[],weights={},targets={},ids=[],
                at=time.strftime('%Y-%m-%d %H:%M',time.gmtime()))
def x28_lessons_alert(why):
    if time.time()-float(X28.get('lerr_tg') or 0)>=3600:
        X28['lerr_tg']=time.time(); tg('⚠️ מעגל הטעויות לא נקרא בנר הזה: אין כניסות חדשות בקניית הטווח, בתנודה, בקציר ובמעבדה (הליבה של V7 והמכירות ממשיכות). '+str(why or '').strip()[:160])
def x28_stamp_last(now,P_=None):
    """V0.11 (B5 fix round, S0-15): the last good confidence stamp, for the lessons when this build's stamp failed, only while it is younger
    than engine_safety.x28_max_age_s (900 s; 0 = no limit, as the cache of V0.10). Older: None, so a min_edge lesson resolves to an entry
    block (fail-closed: the measured edge is not known now). B5 used the last good stamp of any age."""
    try:
        mx_=float(ES('x28_max_age_s',900) or 0); s_=X28.get('stamp_last'); age_=now-float(X28.get('stamp_last_t') or 0)
        if P_ is not None and s_ is not None: P_['stamp_age_s']=round(age_)
        return s_ if s_ is not None and (mx_<=0 or age_<mx_) else None
    except Exception: return None
def x28_extra(force=False):
    """What every account's plan carries from 9.9.24: lessons (the error loop's part: entry blocks, size factors, the rule gates a
    promoted lesson lifts), stamp (the confidence stamp per sleeve and order size), realizable (the measured percent per frame).
    Built at most once a minute from saved summaries; never raises: an empty dict leaves the plan exactly as 9.9.23 made it.
    V0.11 (S0-15, engine_safety.failclosed_parts): the summary, the stamp, the lessons and the realizable percents are each made in their
    own try (V0.10: one try, so a summary of the wrong shape dropped every lesson in force, silently). A lessons part that fails (or a
    lessons.json that exists and cannot be read) gives the fail-closed part (x28_lessons_failed) with a message at most once an hour; a
    failed stamp leaves the lessons resolved against the last good stamp while it is younger than x28_max_age_s (B5 fix round; older: no
    stamp, so min_edge blocks). The outer error returns the last extra only while it is younger
    than engine_safety.x28_max_age_s (900 s; 0 = no limit, V0.10), else the fail-closed part. X28['parts'] says which part was made.
    Off = V0.10 (x28_extra_v010)."""
    if not ES('failclosed_parts',True): return x28_extra_v010(force)
    try:
        now=time.time()
        if not force and X28['extra'] is not None and now-X28['extra_t']<60: return X28['extra']
        with X28L:
            out={}; P_={}; summ=None; lp=None; st_=None; ok_=False
            try: summ=x28_summ()
            except Exception: log('x28 summary',traceback.format_exc()[-300:]); summ=None; P_['summary']='failed'
            if cfgv('stamp','on',True):
                try: ok_=bool((x28_file('state/hist28.json','hist') or {}).get('ok')); st_=STM.for_plan(summ,store_ok=ok_); P_['stamp']='ok'; X28['stamp_last']=st_; X28['stamp_last_t']=now
                except Exception: log('x28 stamp',traceback.format_exc()[-300:]); st_=None; P_['stamp']='failed'
            else: P_['stamp']='off'
            if cfgv('lessons','on',True):
                try:
                    lo_=x28_loop(); lp=lo_.plan(st_ if P_.get('stamp')!='failed' else x28_stamp_last(now,P_))
                    if getattr(lo_,'load_error',None): raise RuntimeError('state/lessons/lessons.json לא נקרא (תקן או מחק אותו; עותק נשמר לצדו): '+str(lo_.load_error)[:100])
                    P_['lessons']='ok'
                except Exception:
                    tb_=traceback.format_exc(); log('x28 lessons',tb_[-300:]); P_['lessons']='failed'; lp=x28_lessons_failed(tb_.strip().splitlines()[-1]); x28_lessons_alert(tb_.strip().splitlines()[-1])
                out['lessons']=lp
            else: P_['lessons']='off'
            if st_ is not None:
                if lp and lp.get('blocks') and P_.get('lessons')=='ok':
                    try: st_=STM.for_plan(summ,store_ok=ok_,lessons=lp)
                    except Exception: log('x28 stamp lessons',traceback.format_exc()[-300:])
                out['stamp']=st_
                if X28['since'] is None: X28['since']=(x28_file('state/stamp.json','stampf') or {}).get('since') or round(now)
                if now-X28['stamp_w']>600:
                    X28['stamp_w']=now
                    try: AIO.write_json(f'{HOME}/state/stamp.json',dict(ok=True,at=st_.get('at'),since=X28['since'],best=st_.get('best'),worst=st_.get('worst'),by_sleeve=st_.get('by_sleeve'),sizes=st_.get('sizes')),fsync=False)
                    except Exception: pass
            if isinstance(summ,dict) and summ.get('ok'):
                try: out['realizable']=x28_realizable(summ); P_['realizable']='ok'
                except Exception: log('x28 realizable',traceback.format_exc()[-300:]); P_['realizable']='failed'
            elif P_.get('summary')!='failed': P_['realizable']='none'
            P_['lessons_as_of']=round(now)
            X28.update(extra=out,extra_t=now,parts=P_); return out
    except Exception:
        tb_=traceback.format_exc(); log('x28 extra',tb_[-300:])
        try:
            mx_=float(ES('x28_max_age_s',900) or 0); ex_=X28.get('extra'); age_=time.time()-float(X28.get('extra_t') or 0)
            if ex_ is not None and (mx_<=0 or age_<mx_): X28['parts']=dict(X28.get('parts') or {},stale_s=round(age_)); return ex_
            out=dict(lessons=x28_lessons_failed(tb_.strip().splitlines()[-1])) if cfgv('lessons','on',True) else {}
            x28_lessons_alert(tb_.strip().splitlines()[-1])
            X28.update(extra=out,extra_t=time.time(),parts=dict(lessons='failed' if out else 'off',stamp='failed',realizable='failed',lessons_as_of=round(time.time())))
            return out
        except Exception: return X28.get('extra') or {}
def x28_extra_v010(force=False):
    """V0.10's x28_extra (engine_safety.failclosed_parts off): one try; on an error the last extra, of any age, or {}.
    B5 fix round: what the switch on left behind is dropped first, so turning it off gives V0.10 at once: the parts it recorded (plan_parts
    merged a stale parts.lessons 'failed', and the executor's plan_parts_gate kept blocking the sleeves other than the core) and a cached
    fail-closed lessons part (V0.10 would have reused it, of any age)."""
    if X28.get('parts') is not None: X28['parts']=None
    if isinstance(X28.get('extra'),dict) and ((X28['extra'].get('lessons') or {}).get('failed')): X28.update(extra=None,extra_t=0.)
    try:
        now=time.time()
        if not force and X28['extra'] is not None and now-X28['extra_t']<60: return X28['extra']
        with X28L:
            out={}; summ=x28_summ(); lp=None; st_=None
            if cfgv('stamp','on',True):
                ok_=bool((x28_file('state/hist28.json','hist') or {}).get('ok')); st_=STM.for_plan(summ,store_ok=ok_)
            if cfgv('lessons','on',True): lp=x28_loop().plan(st_); out['lessons']=lp
            if st_ is not None:
                if lp and lp.get('blocks'): st_=STM.for_plan(summ,store_ok=ok_,lessons=lp)
                out['stamp']=st_
                if X28['since'] is None: X28['since']=(x28_file('state/stamp.json','stampf') or {}).get('since') or round(now)
                if now-X28['stamp_w']>600:
                    X28['stamp_w']=now
                    try: AIO.write_json(f'{HOME}/state/stamp.json',dict(ok=True,at=st_.get('at'),since=X28['since'],best=st_.get('best'),worst=st_.get('worst'),by_sleeve=st_.get('by_sleeve'),sizes=st_.get('sizes')),fsync=False)
                    except Exception: pass
            if summ and summ.get('ok'): out['realizable']=x28_realizable(summ)
            X28.update(extra=out,extra_t=now); return out
    except Exception:
        log('x28 extra',traceback.format_exc()[-300:]); return X28.get('extra') or {}
def hist28_job(full=False):
    """Hourly: the minute files the bot already keeps go into the store (only files that changed since their last reading), and the
    candles of the 27 derived frames they touched are rebuilt. The first run builds everything. Writes state/hist28.json."""
    if not cfgv('hist28','on',True): return None
    t0=time.time(); first=not os.path.exists(x28_path()); lg_=lambda *a: log('hist28',*a)
    s_,S_=HST.build(HOME,full=bool(first or full),log=lg_,rel=cfgv('hist28','path',None),changed_only=not (first or full))
    with X28L: X28['store']=S_
    if cfgv('hist28','repair',False):                    # holes filled from the exchange's own history: the address the engine already uses, nothing new
        try:
            import histfetch as HF
            HF.BITSTAMP=REST; s_['repair']=HF.repair(S_,max_windows=int(cfgv('hist28','repair_windows',20)),log=lg_); S_.derive()
        except Exception as e: s_['repair']=dict(ok=False,error=f'{type(e).__name__}: {e}'[:200])
    st_=S_.stats(); prev=x28_file('state/hist28.json','hist') or {}; vf_=prev.get('verify'); d_=s_.get('derive') or {}
    out=dict(ok=bool(d_.get('ok',st_.get('ok'))) and (vf_ or {}).get('ok') is not False,at=round(time.time()),kind='build' if (first or full) else 'update',day0=st_.get('day0'),day1=st_.get('day1'),days=st_.get('days'),minutes=st_.get('minutes'),traded=st_.get('traded'),
             last_min=st_.get('last_min'),last=CDX._iso(st_.get('last_min')) if st_.get('last_min') else None,journal=st_.get('journal'),file_bytes=st_.get('file_bytes'),frames=st_.get('frames'),alt=st_.get('alt'),ext_daily=st_.get('ext_daily'),
             ingests=st_.get('ingests'),changed_days_total=st_.get('changed_days_total'),read=[{k_:r_.get(k_) for k_ in ('file','added','replaced','skipped','error')} for r_ in (s_.get('ingest') or [])][-12:],derive=d_,repair=s_.get('repair'),
             verify=vf_,crosscheck=prev.get('crosscheck'),basis=prev.get('basis'),verified_at=prev.get('verified_at'),secs=round(time.time()-t0,1))
    HST.stamp(HOME,out); return dict(ok=out['ok'],minutes=out['minutes'],secs=out['secs'])
def hist28_verify_job():
    """Weekly: every day's hash, the 27 frames built again and compared bit for bit, volume conserved, no hole between candles; and
    the store against the minutes the engine holds in memory. The result is kept in state/hist28.json."""
    S_=x28_store()
    if S_ is None: return None
    v_=S_.verify(sample_blocks=cfgv('hist28','verify_blocks',None)); cur=x28_file('state/hist28.json','hist') or {}; cc_=None; HLT.research_checkpoint()      # V0.11 F3 fix round (FB-13)
    try: cc_=HST.crosscheck(S_,CUR.get('m'),days=int(cfgv('hist28','crosscheck_days',30)))
    except Exception as e: cc_=dict(ok=False,why=f'{type(e).__name__}: {e}'[:200])
    bs_=cur.get('basis'); HLT.research_checkpoint()
    try: bs_=HST.basis(S_) if cfgv('hist28','basis',True) else bs_
    except Exception as e: bs_=dict(ok=False,why=f'{type(e).__name__}: {e}'[:200])
    cur=dict(cur,basis=bs_,ok=bool(v_.get('ok')),verify={k_:v_.get(k_) for k_ in ('ok','at','days','minutes','hash_bad','count_bad','order_bad','missing_minutes','expected_minutes','problems','flags','sampled','secs')},crosscheck=cc_,frames=cur.get('frames') or v_.get('frames'))
    cur.setdefault('at',round(time.time())); cur['verified_at']=round(time.time()); HST.stamp(HOME,cur)
    if not v_.get('ok'): tg(f"⚠️ המאגר המלא (28 הטווחים): הבדיקה השבועית מצאה בעיה: {str((v_.get('problems') or ['?'])[0])[:160]}. הפרטים בדף \"היסטוריה מלאה\".")
    return dict(ok=v_.get('ok'),problems=len(v_.get('problems') or []))
def x28_costs():
    """the one cost function, from what the real account paid and what was recorded (costs.py); saved to state/costs.json"""
    b_=ACCTS.get('main') or LVB
    C_=CST.build(HOME,live_state=(b_.st if b_ else None),cfg=dict(conf.get('costs') or {}),measured=fee_meas_on(),min_n=fee_min_n()); C_.save(f'{HOME}/state/costs.json'); return C_
def measure28_job():
    """Daily: 1. what the market did (gross), 2. less the fee and the slippage by order size, 3. what a mechanical pair of orders
    would have taken (realizable), for each of the 28 frames. Before the new run, the proposals of the last one are graded on the
    candles that closed since (state/measure/grade.json): a proposal that does not hold is an error like any other."""
    S_=x28_store()
    if S_ is None or not cfgv('measure28','on',True): return None
    C_=x28_costs(); prev=MSR.load(HOME)
    if prev and prev.get('ok'):
        try: AIO.write_json(f'{HOME}/state/measure/grade.json',MSR.grade(S_,prev,C_),fsync=False)
        except Exception: log('measure grade',traceback.format_exc()[-300:])
    r_=MSR.run(S_,C_,out_dir=f'{HOME}/state/measure',P=(conf.get('measure28') or {}).get('params'),log=lambda *a: log(*a)); X28['extra_t']=0.
    return dict(ok=r_.get('ok'),realizable=r_.get('realizable_frames'),secs=r_.get('secs'))
def learn28_job():
    """Daily: the walk-forward tables of the 28 frames (learn28.py) and their record net of cost; its forecasts go to the board of
    'what each part thinks' as graded rows without a vote."""
    S_=x28_store()
    if S_ is None or not cfgv('learn28','on',True): return None
    r_=L28.run(S_,CST.load(HOME),out_dir=f'{HOME}/state/learn28',P=(conf.get('learn28') or {}).get('params'),log=lambda *a: log(*a)); return dict(ok=r_.get('ok'),alive=r_.get('alive'),secs=r_.get('sec'))
def models_extra():
    """the non-price series the models may read, a day late (what the bot collects): fear and greed, the Binance funding rate"""
    ex_={}
    try:
        fg_=pd.read_csv(f'{HOME}/data/collect/fear_greed.csv'); tc_=[c_ for c_ in fg_.columns if 'time' in c_.lower() or 'date' in c_.lower()][0]; vc_=[c_ for c_ in fg_.columns if c_!=tc_ and pd.api.types.is_numeric_dtype(fg_[c_])][0]
        ex_['fear_greed']=pd.Series(fg_[vc_].values,index=pd.to_datetime(fg_[tc_],utc=True,errors='coerce')).dropna()
    except Exception: pass
    try:
        fb_=pd.read_csv(f'{HOME}/data/collect/funding_binance.csv'); tc_=[c_ for c_ in fb_.columns if 'time' in c_.lower()][0]; vc_=[c_ for c_ in fb_.columns if 'rate' in c_.lower()][0]
        s_=pd.Series(fb_[vc_].astype(float).values,index=pd.to_datetime(fb_[tc_],utc=True,errors='coerce',unit='ms' if pd.api.types.is_numeric_dtype(fb_[tc_]) else None)).dropna(); ex_['funding']=s_.resample('1D').mean()
    except Exception: pass
    return ex_
def models28_job():
    """V0.03, daily: the two new forecasting models (gbm28: gradient-boosted trees; analog2: nearest days by candle shape), walk-forward,
    graded against the base rate; their forecasts go to the board without a vote (research_V0.03/PREREG.md section 6)"""
    S_=x28_store()
    if S_ is None: return None
    d_=GB28.daily_from_store(S_); ex_=models_extra() if cfgv('models28','non_price',True) else None; out_={}
    out_['gbm28']=(GB28.run(d_,extra=ex_,out_path=f'{HOME}/state/gbm28.json') or {}).get('verdict'); HLT.research_checkpoint()      # V0.11 F3 fix round (FB-13)
    out_['analog2']=(AN2.run(d_,extra=ex_,out_path=f'{HOME}/state/analog2.json') or {}).get('verdict')
    return dict(ok=True,**out_)
def magnitude_job():
    """V0.05, daily: the size of the next move (magnitude.py). The days' volatility from the store (kept by day), today's forecasts written
    before their outcome, the history, the vault and the live record graded; alive only with all three (research_V0.05/PREREG.md)"""
    S_=x28_store()
    if S_ is None: return None
    D_=MGT.daily_rv(S_,f'{HOME}/state/magnitude_rv.csv'); HLT.research_checkpoint(); r_=MAGN.run(D_)      # V0.11 F3 fix round (FB-13)
    return dict(ok=bool(r_.get('ok')),alive=r_.get('alive'),why=r_.get('why'))
def magnitude_view():
    v_=x28_file('state/magnitude.json','magnitude') or {}
    return dict(v_,ok=bool(v_.get('ok')),note=v_.get('note') or 'חיזוי גודל התנועה עוד לא רץ (רץ פעם ביום בשרשרת היומית)')
def models_view():
    g_=x28_file('state/gbm28.json','gbm28') or {}; a_=x28_file('state/analog2.json','analog2') or {}
    pick=lambda v_: {k_:v_.get(k_) for k_ in ('ok','made','verdict','alive','hold','fit','bar','today','years','note','why')}
    return dict(ok=True,gbm28=pick(g_),analog2=pick(a_),note='שני מודלי ניבוי חדשים (V0.03), נבדקים מחוץ למדגם מול שיעור הבסיס; בלוח כשורות נמדדות בלי קול.')
def gap28_job():
    """Daily, after the missed report: every gate's ledger (what it missed, what it saved) and where each opportunity was lost"""
    S_=x28_store()
    if S_ is None or not cfgv('gap28','on',True): return None
    v_=GAP.build(HOME,store=S_,C=CST.load(HOME),summ=x28_summ(),days=int(cfgv('gap28','days',30)),log=lambda *a: log(*a)); HLT.research_checkpoint()      # V0.11 F3 fix round (FB-13)
    if HVG_GAP or any(b_._hv_gate_on() for b_ in list(ACCTS.values()) if b_ is not None): hv_gate_gap(refresh=True)      # V0.11 stage 1 (H61-1): the panel's rows of the R3 gate
    return dict(ok=v_.get('ok'),headline=(v_.get('headline') or [None])[0])
def lessons28_job():
    """Daily: every source of errors and misses is read into the error loop (one feed each, each one safe by itself), then the loop's
    cycle: evidence, shadow, ready. Nothing is promoted here: promotion is the user's click."""
    if not cfgv('lessons','on',True): return None
    lp_=x28_loop(); n_={}; gv_=GAP.view(HOME)
    def rows_(fn):
        try: return fn() or []
        except Exception: return []
    n_['gap']=lp_.feed_gap(gv_); n_['errors']=lp_.feed_errors(ERR.view(HOME)); n_['measure']=lp_.feed_measure(x28_file('state/measure/grade.json','grade'))
    b_=ACCTS.get('main') or LVB
    if b_: n_['twins']=lp_.feed_twins(b_.st)
    n_['loop']=lp_.feed_reports('loop',rows_(lambda: [(k_,f"המעגל הסגור: {v_.get('label') or k_}: {v_.get('verdict')} ({str(v_.get('why') or '')[:140]})") for k_,v_ in (LOOP.st.get('verdicts') or {}).items() if v_.get('verdict') in ('נשאר בצל','פספוס לחקירה')]))
    n_['factory']=lp_.feed_reports('factory',rows_(lambda: [(str(r_.get('auto_id') or r_.get('id')),f"מפעל היתרונות: הרעיון {r_.get('auto_id') or r_.get('id')} נבדק ולא עבר ({str(r_.get('result') or '')[:120]})") for r_ in (fac().view().get('results') or [])[-30:] if r_.get('passed') is False]))
    n_['test']=lp_.feed_reports('test',rows_(lambda: [(k_,f"בדיקה אוטומטית נכשלה במחשב הזה: {k_} ({v_.get('fail')} כשלים)") for k_,v_ in json.load(open(f'{HOME}/app/test_results.json',encoding='utf-8')).items() if isinstance(v_,dict) and v_.get('fail')]))
    n_['missed']=lp_.feed_reports('missed',rows_(lambda: [(f"{(MS.load(HOME).get('report') or {}).get('day')}",' '.join(str(x_) for x_ in ((MS.load(HOME).get('report') or {}).get('headline') or [])[:2])[:280])] if (MS.load(HOME).get('report') or {}).get('headline') else []))
    n_['opps']=lp_.feed_reports('opps',rows_(lambda: [('no_edge',str(((OPPS.get('o') or {}).get('no_edge') or {}).get('summary'))[:280])] if ((OPPS.get('o') or {}).get('no_edge') or {}).get('summary') else []))
    v_=lp_.cycle(block_share=(gv_ or {}).get('lesson_block_share')); X28['extra_t']=0.
    for a_ in (v_.get('alerts') or [])[-3:]:
        if a_.get('t') and time.time()-float(a_['t'])<3600: tg('מעגל הטעויות: '+str(a_.get('text'))[:300])
    return dict(ok=True,fed=n_,in_force=v_.get('in_force'),counts=v_.get('counts'))
def research28_job():
    """Weekly: what a candle did inside, over every frame (wicks, the order of the extremes, sequences of children): state/candlex/"""
    S_=x28_store()
    if S_ is None or not cfgv('research28','on',True): return None
    r_=CDX.build(S_,out_dir=f'{HOME}/state/candlex',log=lambda *a: log(*a)); return dict(ok=True,frames=len(r_.get('frames') or {}),secs=r_.get('secs'))
def unified_job():
    """The unified snapshot: every view of the export, every other GET route that has no written reason to be left out, and the
    completeness check (unified.py). Returns the snapshot; state/unified/ keeps it."""
    ex_=export_extra(); src_=open(os.path.abspath(__file__),encoding='utf-8').read()
    for u_ in UNI.routes_of(src_):
        nm_=UNI.view_name(u_)
        if nm_ in ex_ or nm_[4:] in ex_ or UNI.skip_why(u_): continue
        HLT.research_checkpoint()                            # V0.11 F3 fix round (FB-13): one view at a time
        try: ex_[nm_]=json.loads(urllib.request.urlopen(urllib.request.Request(f'http://127.0.0.1:{PORT}{u_}',headers={'User-Agent':'btc-bot-export'}),timeout=30).read().decode('utf-8','replace'))
        except Exception as e: ex_[nm_]={'error':PRV.cut(f'{type(e).__name__}: {e}',200)}
    od_=[]
    for n_,b_ in list(ACCTS.items()):
        try: od_+=[dict(acct=n_,cid=c_,placed=o_.get('placed'),sleeve=o_.get('sleeve'),stamp=o_.get('stamp')) for c_,o_ in list((b_.st.get('orders') or {}).items())]
        except Exception: pass
    off_=[k_ for k_,s_ in (('hist28','hist28'),('costs','measure28'),('measure','measure28'),('learn28','learn28'),('candlex','research28'),('gap','gap28'),('lessons','lessons'),('stamp','stamp')) if not cfgv(s_,'on',True)]
    b0_=ACCTS.get('main') or LVB; so_=bool(cfgv('stamp','on',True)) and (b0_ is None or bool(b0_.safe('stamp_orders',True)))
    return UNI.build(HOME,PKG,ex_,UNI.pages_of(src_),src_,scrub=scrub,lessons_view=x28_loop().view() if cfgv('lessons','on',True) else None,orders=od_,stamp_since=X28.get('since') or (x28_file('state/stamp.json','stampf') or {}).get('since'),stamp_on=so_,off=off_,
                     reasons=bool(cfgv('unified','reasons',True)))      # V0.11 stage 1 (FB-3): every view not collected carries its reason
def fee_watch(ready_=True):
    """V0.02: when the fee the balance measured changes (maker or taker), everything that prices a trade takes it at once: the
    paper accounts, costs.json, and the daily chain (measure, learn, gap, lessons) runs again now instead of at the next 00:40."""
    if not fee_meas_on() or not LVB: return None
    fm_=LVB.fee_model(); key_=(round(float(fm_['rate']),6),round(float(fm_.get('taker') if fm_.get('taker') is not None else fm_['declared'][1]),6))
    if X28.get('fee_key')==key_: return None
    X28['fee_key']=key_
    if PAPER_FEE_MODE=='account':
        p_,_=paper_fee_profile(); PFP.update(p_)                                       # the paper accounts share this dict (W6/W7.EXCHANGES['account'])
    c_=(x28_file('state/costs.json','costsf') or {}); was_=(c_.get('fee_maker'),c_.get('fee_in'))
    C_=x28_costs()
    if c_ and (C_.fee_maker,C_.fee_in)!=was_:
        log('fee changed',fm_.get('source'),key_,'- the daily chain runs again now')
        if ready_: X28['day_try']=time.time(); threading.Thread(target=x28_daily,name='x28_daily_fee',daemon=True).start()
    return key_
X28C={'lock':threading.Lock(),'wait':None,'waits':0,'gave_up':0}
CHAIN_WAIT_MAX_S=20*3600.
def x28_daily():
    """the daily chain, in the order the parts feed each other: measure, learn, gap, lessons, the snapshot. One heavy job at a time.
    V0.11 F3 fix round (jobs.research_chain_wait, default on; the research gate on): a part the research gate holds (the night window, the
    RAM guard) or the 9.9.4 memory wait holds is asked again every few minutes and the parts after it wait for it, at most
    CHAIN_WAIT_MAX_S; before, the chain went on and gap and lessons ran on the previous day's measure and learn, and the held part ran
    alone later. One chain at a time (x28_sched asks again every 6 hours). Off = F3 (the chain goes on)."""
    cw_=HLT.GATE['mode']!='off' and bool((conf.get('jobs') or {}).get('research_chain_wait',True))
    if cw_ and not X28C['lock'].acquire(blocking=False):
        if threading.current_thread().name in ('x28_daily_fee','x28_daily_ask'): X28C['again']=True      # a fee change or the owner's click: the whole chain again after this one
        return
    try:
        for nm_,fn_,sec_ in (('measure28',measure28_job,'measure28'),('learn28',learn28_job,'learn28'),('models28',models28_job,'models28'),('magnitude',magnitude_job,'magnitude'),('gap28',gap28_job,'gap28'),('lessons28',lessons28_job,'lessons'),('unified28',unified_job,'unified')):
            if cfgv(sec_,'on',True):
                try:
                    if not cw_: JOBS.run(nm_,fn_,wait=3600,tries=0); continue
                    t_end=time.time()+CHAIN_WAIT_MAX_S
                    while JOBS.run(nm_,fn_,wait=3600,tries=0,_rerun=False) is HLT.DEFERRED:
                        if time.time()>=t_end:
                            X28C['gave_up']+=1; log('x28 chain','gave up waiting for',nm_); JOBS.run(nm_,fn_,wait=3600,tries=0); break
                        if X28C['wait'] is None or X28C['wait'].get('part')!=nm_: X28C['wait']=dict(part=nm_,since=round(time.time())); X28C['waits']+=1
                        time.sleep(HLT.WAIT_RECHECK_S)
                    X28C['wait']=None
                except Exception: log(nm_,traceback.format_exc()[-300:])
    finally:
        X28C['wait']=None
        if cw_:
            X28C['lock'].release()
            if X28C.pop('again',False): threading.Thread(target=x28_daily,name='x28_daily_fee',daemon=True).start()
def x28_weekly():
    for nm_,fn_,sec_ in (('hist28_verify',hist28_verify_job,'hist28'),('research28',research28_job,'research28')):
        if cfgv(sec_,'on',True):
            try: JOBS.run(nm_,fn_,wait=3600,tries=0)
            except Exception: log(nm_,traceback.format_exc()[-300:])
def x28_sched():
    """The clock of 9.9.24. Hourly: the minutes into the store. Daily (after 00:40 UTC, when the missed report is in, or when the
    last run is more than a day old): the chain. Weekly: the store's full check and the candle-structure statistics. What ran is read
    from the files' own times, so a restart does not run a chain again."""
    time.sleep(float(cfgv('hist28','start_delay_s',300)))
    while True:
        try:
            n_=dt.datetime.now(dt.timezone.utc); h_=n_.strftime('%Y-%m-%d %H'); now=time.time()
            if cfgv('hist28','on',True) and X28['hour']!=h_ and (n_.minute>=7 or not os.path.exists(x28_path())):
                X28['hour']=h_; JOBS.thread('hist28' if os.path.exists(x28_path()) else 'hist28_build',hist28_job,wait=1800,tries=1)
            ready_=os.path.exists(x28_path()) and (x28_file('state/hist28.json','hist') or {}).get('minutes')
            if ready_ and now-X28['day_try']>6*3600:
                a_=x28_age('state/measure/summary.json') if cfgv('measure28','on',True) else x28_age('state/lessons/lessons.json')
                if a_ is None or a_>26*3600 or (a_>20*3600 and n_.hour==0 and n_.minute>=40):
                    X28['day_try']=now; threading.Thread(target=x28_daily,name='x28_daily',daemon=True).start()
            if now-float(X28.get('fee_try') or 0)>3600:
                X28['fee_try']=now
                try: fee_watch(ready_)
                except Exception: log('fee watch',traceback.format_exc()[-300:])
                try: fee_charge_watch()          # V0.11 stage 1 (P58): an alert when CEX.IO starts charging a fee
                except Exception: log('fee charge watch',traceback.format_exc()[-300:])
            if ready_ and now-X28['week_try']>24*3600:
                a_=x28_age('state/candlex/summary.json'); v_=(x28_file('state/hist28.json','hist') or {}).get('verified_at')
                if (a_ is None or a_>7*86400 or v_ is None or now-float(v_)>7*86400) and now-STARTED>float(cfgv('hist28','weekly_delay_s',3600)):
                    X28['week_try']=now; threading.Thread(target=x28_weekly,name='x28_weekly',daemon=True).start()
        except Exception: log('x28 sched',traceback.format_exc()[-300:])
        time.sleep(60)
def x28_jobs_view(): return {k_:{a_:j_.get(a_) for a_ in ('label','last_ok','last_s','runs','fails','error','cause','waiting_since','last_fail')} for k_,j_ in list(JOBS.jobs.items()) if k_ in X28_JOBS}
def hist28_view():
    v_=x28_file('state/hist28.json','hist') or dict(ok=False,never=True,why='המאגר המלא עוד לא נבנה. הוא נבנה לבד בדקות הראשונות אחרי ההפעלה, מקובצי הדקות שהבוט כבר שומר, ומתעדכן כל שעה.')
    return dict(v_,on=bool(cfgv('hist28','on',True)),table=TF28.table(),groups=[dict(he=g_,names=list(ns_)) for g_,ns_ in TF28.GROUPS],path='data/hist/btc.sqlite',jobs=x28_jobs_view(),running=JOBS.running,
                candlex=x28_file('state/candlex/summary.json','cdx'),note='כל הדקות נשמרות פעם אחת; 27 הטווחים האחרים נגזרים מהן בלי עיגול ובלי ממוצע (פתיחה ראשונה, שיא מרבי, שפל מזערי, סגירה אחרונה, נפח בסכום שלם של סטושי). 2Y עד 8Y: נרות בודדים בכל ההיסטוריה, מתוארים ולא משמשים לסטטיסטיקה.')
def x28_em(x,default=None):
    """a moment from the page: epoch minutes, epoch seconds or a date / time text (UTC) -> epoch minutes"""
    try:
        if x in (None,''): return default
        try: f_=float(x); return int(f_ if f_<1e9 else f_//60)
        except ValueError: return int(pd.Timestamp(str(x).replace('T',' '),tz='UTC').timestamp()//60)
    except Exception: return default
def hist28_candles(q):
    """candles of one of the 28 frames from the store, newest last, with what each did inside (which extreme came first)"""
    S_=x28_store(); n_=TF28.name_of(q('tf') or 'h1')
    if S_ is None: return dict(ok=False,why='המאגר המלא עוד לא נבנה')
    if n_ is None: return dict(ok=False,why='טווח לא מוכר: אחד מ-28 הטווחים (למשל m1, h3, d1, w1, mo1, y1)')
    lim_=max(1,min(2000,int(float(q('limit') or 300)))); a_=x28_em(q('from')); b_=x28_em(q('to')); last_=S_.last_min()
    if last_ is None: return dict(ok=False,why='אין דקות במאגר')
    if n_=='1m':
        b_=min(last_+1,b_ if b_ is not None else last_+1); a_=max(b_-lim_,a_ if a_ is not None else b_-lim_); R=CDX.minutes(S_,a_,b_)
    else: R=S_.bars(n_,a_,b_,limit=lim_,tail=a_ is None)
    rows=[]
    for i in range(len(R['o'])):
        t0_=int(R['t0'][i]); ih_=int(R['ih'][i]) if 'ih' in R else -1; il_=int(R['il'][i]) if 'il' in R else -1; tie_=bool(R['tie'][i]) if 'tie' in R else True; o_=float(R['o'][i])
        rows.append(dict(t=t0_*60,at=CDX._iso(t0_),o=o_,h=float(R['h'][i]),l=float(R['l'][i]),c=float(R['c'][i]),v=round(float(R['vs'][i])/1e8,8),n=int(R['n'][i]),done=bool(R['done'][i]) if 'done' in R else True,
                         first='?' if (tie_ or ih_<0 or il_<0) else ('high' if ih_<il_ else 'low'),high_at=CDX._iso(ih_) if ih_>=0 else None,low_at=CDX._iso(il_) if il_>=0 else None,
                         up=round((float(R['h'][i])/o_-1)*100,4) if o_>0 else None,down=round((float(R['l'][i])/o_-1)*100,4) if o_>0 else None,body=round((float(R['c'][i])/o_-1)*100,4) if o_>0 else None))
    return dict(ok=True,tf=n_,he=TF28.HE[n_],safe=TF28.SAFE[n_],rows=rows,n=len(rows),last=CDX._iso(last_))
def candlex_view(q):
    """What a candle did inside. mode: tree (parent -> child -> grandchild), compare (one moment in all 28 frames), stats (the
    frame's saved statistics). t: the moment (default: the last closed candle of the frame)."""
    md_=q('mode') or 'tree'; n_=TF28.name_of(q('tf') or 'h1')
    if n_ is None: return dict(ok=False,why='טווח לא מוכר')
    if md_=='stats':
        try: return dict(ok=True,tf=n_,stats=json.load(open(f'{HOME}/state/candlex/{TF28.SAFE[n_]}.json',encoding='utf-8')))
        except Exception: return dict(ok=False,why='הסטטיסטיקה של מבנה הנרות עוד לא נבנתה (רצה פעם בשבוע)')
    S_=x28_store()
    if S_ is None: return dict(ok=False,why='המאגר המלא עוד לא נבנה')
    last_=S_.last_min()
    if last_ is None: return dict(ok=False,why='אין דקות במאגר')
    t_=x28_em(q('t'))
    if md_=='compare': return CDX.compare(S_,t_)
    if t_ is None:
        k_=int(TF28.cid(np.array([last_]),n_)[0]); t1_=int(TF28.bounds(n_,np.array([k_]))[1][0]); k_=k_ if t1_<=last_+1 else k_-1
    else: k_=int(TF28.cid(np.array([min(t_,last_)]),n_)[0])
    dp_=max(1,min(4,int(float(q('depth') or 2)))); pk_=q('pick') or 'extremes'
    if pk_ not in ('extremes','range','all'):
        try: pk_=[int(x_) for x_ in str(pk_).split(',') if x_.strip()][:6] or 'extremes'
        except Exception: pk_='extremes'
    ld_=[x_ for x_ in (TF28.name_of(y_) for y_ in str(q('ladder') or '').split(',') if y_.strip()) if x_] or None
    if md_=='path': return CDX.path(S_,n_,k_,depth=dp_,rec_dir=f'{HOME}/data/record')
    r_=CDX.decompose(S_,n_,k_,ladder=ld_,depth=dp_,pick=pk_,rec_dir=f'{HOME}/data/record'); r_['cid']=k_; r_['prev_t']=int(TF28.bounds(n_,np.array([k_-1]))[0][0]); r_['next_t']=int(TF28.bounds(n_,np.array([k_+1]))[0][0]); return r_
def measure_view():
    s_=x28_summ() or dict(ok=False,never=True,why='המדידה עוד לא רצה. היא רצה פעם ביום אחרי שהמאגר המלא נבנה: 1. ברוטו, 2. נטו אחרי עמלה והחלקה, 3. בר-מימוש.')
    try: au_=CST.audit(CST.load(HOME))
    except Exception as e: au_=dict(error=type(e).__name__)
    return dict(s_,on=bool(cfgv('measure28','on',True)),learn28=x28_l28(),grade=x28_file('state/measure/grade.json','grade'),costs_now=x28_file('state/costs.json','costsf'),audit=au_,table=TF28.table(),jobs=x28_jobs_view(),
                targets={sl_:x28_levels(sl_) for sl_ in ('swing','harvest')},targets_real={sl_:x28_target_real(sl_) for sl_ in ('swing','harvest')})
def measure_frame_view(q):
    n_=TF28.name_of(q('tf') or 'd1')
    if n_ is None: return dict(ok=False,why='טווח לא מוכר')
    out=dict(ok=True,tf=n_,he=TF28.HE[n_])
    for k_,d_ in (('measure','measure'),('learn28','learn28'),('candlex','candlex')):
        try: out[k_]=json.load(open(f'{HOME}/state/{d_}/{TF28.SAFE[n_]}.json',encoding='utf-8'))
        except Exception: out[k_]=None
    return out
def gap_view(): return dict(GAP.view(HOME),on=bool(cfgv('gap28','on',True)),gates=GAP.gates_view(),stages=[dict(code=s_,he=GAP.STAGE_HE[s_]) for s_ in GAP.STAGES],jobs=x28_jobs_view())
def lessons_view():
    if not cfgv('lessons','on',True): return dict(ok=False,off=True,why='מעגל הטעויות כבוי בהגדרות (lessons.on)')
    b_=ACCTS.get('main') or LVB; v_=x28_loop().view()
    return dict(v_,on=True,gate_on=bool(b_.safe('lessons_gate',True)) if b_ else None,override=bool((b_.st.get('overrides') or {}).get('lessons')) if b_ else None,relaxable=[dict(code=c_,he=(GAP.GATES.get(c_) or {}).get('he')) for c_ in LSN.RELAXABLE],
                gap_at=(GAP.view(HOME) or {}).get('at'),jobs=x28_jobs_view(),applies='שינוי בלחיצה נכנס לתוכנית של החשבונות בנר הבא (עד 5 דקות)')
def stamp_view():
    e_=x28_extra(); s_=e_.get('stamp')
    if not s_: return dict(ok=False,why='החותמת כבויה בהגדרות (stamp.on)' if not cfgv('stamp','on',True) else 'החותמת עוד לא חושבה')
    mg_={k_:dict(today=v_.get('today'),alive=v_.get('alive')) for k_,v_ in ((x28_file('state/magnitude.json','magnitude') or {}).get('sources') or {}).items()}      # V0.05: context, not part of the grade
    return dict(ok=True,stamp=s_,since=X28.get('since'),grades=STM.HE,sleeve_tf=STM.SLEEVE_TF,realizable=e_.get('realizable'),lessons=e_.get('lessons'),move_size=mg_,
                note='החותמת מתעדת ואינה חוסמת: היא מוצמדת לכל פקודה ונכנסת ליומן. חסימה היא רק דרך לקח במעגל הטעויות.')
def unified_view(): return dict(UNI.view(HOME),jobs=x28_jobs_view())
def x28_digest():
    """a few lines of each part for the AI brain's context"""
    out={}
    for k_,fn_ in (('measured',lambda: [(x28_summ() or {}).get('headline') or 'המדידה עוד לא רצה']+[f"{TF28.HE[n_]}: {f_.get('p')}% בר-מימוש ({f_.get('kind')}, פגיעה {f_.get('hit_pct')}%)" for n_,f_ in ((x28_extra().get('realizable') or {}).get('frames') or {}).items() if f_.get('p') is not None][:10]),
                   ('learn28',lambda: L28.digest(x28_l28())),('gap',lambda: GAP.digest(GAP.view(HOME))),('lessons',lambda: LSN.digest(x28_loop().view()) if cfgv('lessons','on',True) else ['כבוי']),
                   ('stamp',lambda: {sl_:dict(grade=(v_['by_size'].get('100') or {}).get('grade'),edge_net=(v_['by_size'].get('100') or {}).get('edge_net'),tf=v_.get('tf')) for sl_,v_ in ((x28_extra().get('stamp') or {}).get('by_sleeve') or {}).items()})):
        try: out[k_]=fn_()
        except Exception: out[k_]=None
    return out
def x28_req():
    """the state of the parts of 9.9.24 in a few fields, for the requirements page and the card every page carries"""
    out={}
    try:
        h_=x28_file('state/hist28.json','hist') or {}; out['hist']=dict(ok=h_.get('ok'),never=not h_,minutes=h_.get('minutes'),days=h_.get('days'),last=h_.get('last'),file_mb=round((h_.get('file_bytes') or 0)/1e6,1),verify=(h_.get('verify') or {}).get('ok'),
                                                                     verified_at=h_.get('verified_at'),age_min=None if not h_.get('at') else round((time.time()-float(h_['at']))/60),frames=len(h_.get('frames') or []) or None,on=bool(cfgv('hist28','on',True)))
    except Exception: pass
    try:
        sm_=x28_summ() or {}; rz_=[n_ for n_,f_ in (sm_.get('frames') or {}).items() if any(((f_.get('real') or {}).get(k_) or {}).get(str(int(MSR.P0['ref_usd'])),{}).get('realizable') is not None for k_ in ('open','pull'))]
        out['measure']=dict(ok=sm_.get('ok'),never=not sm_,at=sm_.get('at'),frames=len(sm_.get('frames') or {}),alive=rz_,bar=sm_.get('bar'),headline=sm_.get('headline'),on=bool(cfgv('measure28','on',True)))
    except Exception: pass
    try: l_=x28_l28() or {}; out['learn28']=dict(ok=l_.get('ok'),never=not l_,at=l_.get('at'),alive=l_.get('alive'),on=bool(cfgv('learn28','on',True)))
    except Exception: pass
    try: c_=x28_file('state/candlex/summary.json','cdx') or {}; out['candlex']=dict(never=not c_,at=c_.get('at'),frames=len(c_.get('frames') or {}),on=bool(cfgv('research28','on',True)))
    except Exception: pass
    try:
        g_=GAP.view(HOME) or {}; o_=g_.get('opportunities') or {}; out['gap']=dict(ok=g_.get('ok'),never=not g_.get('ok'),at=g_.get('at'),n=o_.get('n'),capture_pct=o_.get('capture_pct'),ledger=len((g_.get('ledger') or {}).get('rows') or []),
                                                                               block_lines=(g_.get('blocks') or {}).get('lines'),gates=len(GAP.GATES),on=bool(cfgv('gap28','on',True)))
    except Exception: pass
    try:
        if cfgv('lessons','on',True): v_=x28_loop().view(); out['lessons']=dict(on=True,mode=v_.get('mode'),mode_he=v_.get('mode_he'),in_force=v_.get('in_force'),counts=v_.get('counts'),repeats=v_.get('repeats'),n=len(v_.get('lessons') or []),cycled=v_.get('cycled'))
        else: out['lessons']=dict(on=False)
    except Exception: pass
    try: e_=X28.get('extra') or {}; b_=(e_.get('stamp') or {}).get('best') or {}; out['stamp']=dict(on=bool(cfgv('stamp','on',True)),since=X28.get('since'),best=b_.get('grade'),ready=sum(1 for sl_ in ((e_.get('stamp') or {}).get('by_sleeve') or {}).values() if (sl_['by_size'].get('100') or {}).get('ready')))
    except Exception: pass
    try: u_=UNI.view(HOME); out['unified']=dict(ok=u_.get('ok'),never=bool(u_.get('never')),at=u_.get('at'),n_missing=(u_.get('completeness') or {}).get('n_missing'),headline=u_.get('headline'))
    except Exception: pass
    return out
X28V={'t':0.,'v':None}
def x28_view():
    """One small view for the card of 9.9.24 that every page of the bot carries (app/x28.js): the stamp, the loop, the 28 frames in
    the binding order (gross, net, realizable), the gates and the opportunities, the store, the snapshot. Saved files and the plan
    part only; kept 20 seconds."""
    now=time.time()
    if X28V['v'] is not None and now-X28V['t']<20: return X28V['v']
    out=dict(ok=True,version=PKG,at=round(now),order=['1. ברוטו: מה שהשוק עשה','2. נטו: אחרי עמלה והחלקה לפי גודל הפקודה','3. בר-מימוש: מה שזוג פקודות מכני בלי ידיעת העתיד היה לוקח'],parts=x28_req(),jobs=x28_jobs_view())
    def part(k_,fn_):
        try: out[k_]=fn_()
        except Exception as e: out[k_]=dict(error=f'{type(e).__name__}: {e}'[:160])
    e_=x28_extra()
    def frames_():
        rz_=(e_.get('realizable') or {}).get('frames') or {}; l_=(x28_l28() or {}).get('frames') or {}; rows=[]
        for n_ in TF28.NAMES:
            r_=rz_.get(n_) or {}; q_=l_.get(n_) or {}; nw_=q_.get('now') or {}
            rows.append(dict(name=n_,he=TF28.HE[n_],safe=TF28.SAFE[n_],gross=r_.get('gross_up_p50'),cost=r_.get('cost_pct'),net=r_.get('net_up_p50'),real=r_.get('p'),kind=r_.get('kind'),hit=r_.get('hit_pct'),why=r_.get('why'),
                             learn=q_.get('verdict'),sample=q_.get('sample'),first=nw_.get('first_expected'),p_up=nw_.get('p_up'),lean=nw_.get('lean'),up_p50=nw_.get('up_p50'),down_p50=nw_.get('down_p50')))
        return rows
    part('frames',frames_)
    def stamp_():
        s_=e_.get('stamp')
        if not s_: return dict(on=bool(cfgv('stamp','on',True)),sleeves={})
        return dict(on=True,at=s_.get('at'),since=X28.get('since'),grades=STM.HE,sleeves={sl_:dict(tf=v_.get('tf'),he=TF28.HE.get(v_.get('tf')),**{k_:(v_['by_size'].get('100') or {}).get(k_) for k_ in ('grade','score','ready','edge_net','p','p_hit','t','t_req','n_eff','verdict','basis','why','lessons_against','cost_pct')}) for sl_,v_ in (s_.get('by_sleeve') or {}).items()})
    part('stamp',stamp_)
    def lessons_():
        if not cfgv('lessons','on',True): return dict(on=False)
        v_=x28_loop().view(); b_=ACCTS.get('main') or LVB
        return dict(on=True,mode=v_.get('mode'),mode_he=v_.get('mode_he'),in_force=v_.get('in_force'),counts=v_.get('counts'),repeats=v_.get('repeats'),block_share=v_.get('block_share'),status_he=v_.get('status_he'),plan={k_:(v_.get('plan') or {}).get(k_) for k_ in ('enforce','blocks','size','min_edge','relax','targets','weights')},
                    gate_on=bool(b_.safe('lessons_gate',True)) if b_ else None,override=bool((b_.st.get('overrides') or {}).get('lessons')) if b_ else None,alerts=(v_.get('alerts') or [])[-3:],
                    list=[dict({k_:L_.get(k_) for k_ in ('id','src','key','kind','effect','value','sleeve','status','code','tf')},text=str(L_.get('text') or '')[:160],repeat=(L_.get('repeat') or {}).get('count') or 0,n=(L_.get('evidence') or {}).get('n'),t=(L_.get('evidence') or {}).get('t')) for L_ in (v_.get('lessons') or [])[:80]])
    part('lessons',lessons_)
    def gap_():
        g_=GAP.view(HOME) or {}
        if not g_.get('ok'): return dict(ok=False,why=g_.get('why') or 'דוח הפער עוד לא נבנה (רץ פעם ביום)')
        o_=g_.get('opportunities') or {}; lr_=sorted((g_.get('ledger') or {}).get('rows') or [],key=lambda r_: -abs(float(r_.get('net_usd') or r_.get('value_usd') or 0)))[:10]
        bl_,_bad=GAP.read_blocks(HOME,now-86400.,now+60.)
        return dict(ok=True,at=g_.get('at'),days=g_.get('days'),headline=g_.get('headline'),round_trip_pct=g_.get('round_trip_pct'),n=o_.get('n'),big=o_.get('big'),capture_pct=o_.get('capture_pct'),by_stage=o_.get('by_stage'),by_class=o_.get('by_class'),ledger=lr_,ledger_note=(g_.get('ledger') or {}).get('note'),
                    lesson_block_share=g_.get('lesson_block_share'),exits=g_.get('exits'),last_blocks=[dict(t=r_.get('t'),acct=r_.get('acct'),code=r_.get('code'),he=(GAP.GATES.get(r_.get('code')) or {}).get('he'),sleeve=r_.get('sleeve'),want_usd=r_.get('want_usd'),got_usd=r_.get('got_usd')) for r_ in bl_[-12:]][::-1],blocks_24h=len(bl_))
    part('gap',gap_)
    part('costs',lambda: {k_:(x28_file('state/costs.json','costsf') or {}).get(k_) for k_ in ('fee_in','fee_out','fee_src','slip_src','slip_measured','base_round_trip_pct','table','days_recorded','at')})
    def orders_():
        rows=[]
        for n_,b_ in list(ACCTS.items()):
            for c_,o_ in list((b_.st.get('orders') or {}).items()):
                try: rows.append(dict(acct=n_,cid=c_,placed=float(o_.get('placed') or 0),side=o_.get('side'),sleeve=o_.get('sleeve'),usd=o_.get('usd'),status=o_.get('status'),stamp=o_.get('stamp'),lessons=o_.get('lessons')))
                except Exception: pass
        rows.sort(key=lambda r_: -r_['placed']); return dict(n=len(rows),stamped=sum(1 for r_ in rows if r_.get('stamp')),rows=rows[:40])
    part('orders',orders_)
    part('targets',lambda: dict(levels={sl_:x28_levels(sl_) for sl_ in ('swing','harvest')},real={sl_:x28_target_real(sl_) for sl_ in ('swing','harvest')}))
    part('candlex',lambda: dict(at=(x28_file('state/candlex/summary.json','cdx') or {}).get('at'),rows=[dict(name=n_,safe=TF28.SAFE[n_],**((x28_file('state/candlex/summary.json','cdx') or {}).get('frames') or {}).get(n_,{})) for n_ in TF28.NAMES if n_ in ((x28_file('state/candlex/summary.json','cdx') or {}).get('frames') or {})]))
    part('glossary',lambda: X28_WORDS)
    X28V.update(t=now,v=out); return out
X28_WORDS=[('ברוטו','מה שהשוק עשה בפועל, לפני כל עלות: מהפתיחה לשיא, מהפתיחה לשפל, ומהפתיחה לסגירה. נמדד, לא נקבע מראש.'),
           ('נטו','הברוטו פחות עמלת הכניסה, עמלת היציאה (0.25% לכל צד, או מה ששולם בפועל) וההחלקה לפי גודל הפקודה.'),
           ('בר-מימוש','האחוז שזוג פקודות מכני (קנייה בפתיחה או בנסיגה, מכירה בלימיט או בסגירה) היה לוקח בלי לדעת את העתיד, ורק אם עבר את רף הראיות בתקופת המבחן. "אין" הוא תשובה חוקית.'),
           ('חותמת','ציון A עד D לכל המלצה ופקודה: כמה ראיות עומדות מאחוריה (מובהקות, אחוז בר-מימוש, עמידות, גודל מדגם, איכות הנתונים). החותמת מתעדת ואינה חוסמת.'),
           ('לקח','מסקנה שמעגל הטעויות הפיק מטעות, מהחמצה או משער שעלה כסף. לקח מהדק חוסם כניסה, מקטין גודל או מעלה רף; לקח מרחיב משנה יעד, משקל או מרים שער.'),
           ('צל','לקח או שיטה שרצים על הנייר בלבד ונמדדים, בלי לגעת בכסף אמיתי, עד שיש מספיק ראיות וקידמת בלחיצה.'),
           ('מצב a / מצב c','a: לקח מהדק חל מיד גם בחשבון האמיתי, לקח מרחיב רץ קודם בצל. c (ברירת המחדל): כל לקח רץ קודם בצל. הבחירה בלחיצה בדף "מעגל הטעויות".'),
           ('קוד שער','שם קבוע לכל סיבה שעצרה או הקטינה פקודה (למשל min_exchange). לפיו נספר כמה כל שער חסך וכמה החמיץ.'),
           ('פנקס שערים','לכל שער: כמה פעמים עצר, כמה הפסד חסך וכמה רווח החמיץ, לפי מה שקרה אחרי החסימה בלבד.'),
           ('הקצה הראשון','מה נקבע קודם בתוך הנר, השיא או השפל. נמדד מהדקות; בתוך דקה אחת הסדר לא ידוע ונספר לרעת העסקה.'),
           ('28 הטווחים','דקה, 5, 10, 15, 30 דקות; 1, 2, 3, 4, 6, 10, 12 שעות; 1, 2, 3 ימים; 1, 2, 3 שבועות; 1, 2, 4, 6 חודשים; 1, 2, 3, 4, 6, 8 שנים. כולם נגזרים מהדקות בלי עיגול.'),
           ('n אפקטיבי','מספר הנרות הלא-חופפים שעליהם נשענת מדידה. מתחת ל-10: "לא הוכרע" ומשקל 0; 10 עד 30: מדווח בלבד.')]
def x28_missed():
    """what the missed report reads from the measurement (9.9.24): the measured round-trip cost and, per window, the realizable percent
    of its frame (None where there is none). None = the report of 9.9.23 (the switch off, or nothing measured yet)."""
    try:
        if not cfgv('measure28','on',True) or not cfgv('measure28','missed',True): return None
        C_=CST.load(HOME); summ=x28_summ() or {}; u_=float(MSR.P0['ref_usd']); p_={}; why_={}
        for lab_ in ('15m','1h','4h','1d'):
            r_=MSR.realizable(summ,lab_,u_) if summ.get('ok') else {}; b_=next((x for x in (r_.get('items') or []) if x.get('source')=='open' and x.get('realizable') is not None),None)
            p_[lab_]=None if b_ is None else float(b_['realizable'])/100.; why_[lab_]=None if b_ is not None else (r_.get('why') or 'המדידה עוד לא רצה')
        return dict(cost_limit=float(C_.limit_exit(u_)),cost_close=float(C_.market_exit(u_)),usd=u_,at=summ.get('at'),p=p_,why=why_)
    except Exception: return None
def missed_job(day):
    """8.0: the missed-opportunity report of one UTC day (yesterday at 00:15 UTC; today on request)."""
    m_=CUR.get('m')
    if m_ is None: raise RuntimeError('אין עדיין נרות דקה')
    t0=pd.Timestamp(day,tz='UTC'); mm=m_[(m_.index>=t0)&(m_.index<t0+pd.Timedelta(days=1))]
    snaps=[r_ for r_ in SNAP.range(int(t0.timestamp()),int(t0.timestamp())+86400,kinds=('m',),every=1)]
    led=[]
    try:
        tt=pd.to_datetime(pd.read_csv(LED7)['time'],utc=True); led=[dict(t=int(x.timestamp())) for x in tt if t0<=x<t0+pd.Timedelta(days=1)]
    except Exception: pass
    au=None
    try: au=(LVB.status or {}).get('equity') if LVB else None
    except Exception: pass
    mv_=mm_missed()          # V0.11 stage 1 (P58): NEED under the minimum-move policy (None: stage 0 exactly)
    HLT.research_checkpoint()                                # V0.11 F3 fix round (FB-13)
    r_=MS.build(mm,day,home=HOME,snaps=snaps,paper_ledger=led,account_usd=au,gates=swing_gates(),measured=x28_missed(),**({} if mv_ is None else dict(move=mv_)))
    if ES('fee_display_min_move',True): r_['fee_hidden']=True          # the page shows the threshold as the minimum move, not the fee
    if mv_ is not None and mv_['mode']=='shadow' and abs(float(mv_['policy'])-float(MS.NEED))>1e-12:
        MMV.record(f'{HOME}/state','missed_need',MS.NEED,mv_['policy'],key=day,ctx=dict(day=day,would_count=(r_.get('move_policy') or {}).get('would_count'),count={k_:(v_ or {}).get('with_move') for k_,v_ in (r_.get('summary') or {}).items()}))
    MS.save(HOME,r_); return r_
def swing_gates():
    """9.9.3 (N9): how the main account gates the swing sleeve (for the missed report and whynot): the sleeve switch, swing_real,
    the phrase, and the model's threshold."""
    if not LVB: return {}
    try: th_=((LVB.plan or {}).get('swing') or {}).get('theta')
    except Exception: th_=None
    if ES('swing_truth',True) and hasattr(LVB,'swing_state'):
        # V0.11 stage 1 (FB-6, engine_safety.swing_truth): the same record /control and the live page read (livebot.swing_state), plus its words
        g_=LVB.swing_state()
        return dict(swing_on=g_['sleeve_on'],swing_real=g_['switch'],swing_needs_confirm=g_['needs_approval'],swing_ok=g_['approved'],swing_theta=th_,mode=g_['mode'],real=g_['real'],he=g_['he'])
    return dict(swing_on=bool((LVB.cfg.get('sleeves') or {}).get('swing',True)),swing_real=bool(LVB.safe('swing_real',False)),swing_needs_confirm=bool(LVB.safe('swing_needs_confirm',True)),
                swing_ok=bool((LVB.st.get('swing_ok') or {}).get('on')),swing_theta=th_,mode=LVB.st.get('mode'))
def missed_loop():
    done=None
    while True:
        time.sleep(60)
        try:
            n_=dt.datetime.now(dt.timezone.utc); y_=(n_-dt.timedelta(days=1)).strftime('%Y-%m-%d')
            if n_.hour==0 and n_.minute>=15 and done!=y_ and CUR.get('m') is not None:
                done=y_; JOBS.thread('missed',missed_job,y_,wait=3600)
        except Exception: log('missed loop',traceback.format_exc()[-300:])
def requirements_view():
    try: h_=health_view()
    except Exception: h_={}
    try: hv_=SNAP.info()
    except Exception: hv_={}
    try: ms_=MS.load(HOME)
    except Exception: ms_={}
    lv_=(LVB.status or {}) if LVB else {}
    r99_={}
    try:
        fr_=fac().read('results.jsonl'); r99_['factory']=dict(ideas=len(fac().st['ideas']),tested=len(fr_),passed=sum(1 for x_ in fr_ if x_.get('passed')),candidates=len(fac().eligible()))
    except Exception: pass
    try: r99_['ranges']=(cached('ranges_grade',lambda: rgm().grade(hourly_closes(),minute_close_at()),900) or {}).get('1h') or {}
    except Exception: pass
    try: r99_['targets']=dict(days=len(pln().rows()))
    except Exception: pass
    try:
        rv_=ready_view(); r99_['ready']=dict(ready=rv_.get('ready'),n=len(rv_.get('checks') or []),ok_n=sum(1 for c_ in rv_.get('checks') or [] if c_.get('ok')),waiting=sum(1 for c_ in rv_.get('checks') or [] if not c_.get('ok')))
    except Exception: pass
    r99_['f4']=(((R99.get('f4') or {}).get('verdict') or {}).get('verdict'))
    r99_['experiment']=next((b_.st.get('experiment') for b_ in ACCTS.values() if b_ and (b_.st.get('experiment') or {}).get('state')=='on'),None) or {}
    return RQ.status(dict(r99=r99_,x24=x28_req(),version=PKG,errors=S.get('errors'),shrink1d=S.get('shrink1d'),portfolio=S.get('portfolio'),steps_f2=S.get('steps_f2'),live=lv_,health=h_,snap=hv_,missed=ms_,paper_fee=dict(mode=PAPER_FEE_MODE,rate=PFP.get('fm')),others=OTHERS['list'],
                          tm_last=TMC.get('last'),margins=[dict(name=n,stage=m.st.get('stage'),discovery=m.st.get('discovery')) for n,m in MARG.items()],installs=None,loop=LOOP.view(),core_mode=(LVB.st.get('core_mode') if LVB else None),aibrain=dict(decisions=len(AIB.st['decisions']),authority=AIB.st['authority'],record=AIB.record()),engine9=dict(ready=P9.M is not None,lessons=len(P9.st['lessons']),graded=sum((s_ or {}).get('n',0) for s_ in P9.st['score'].values()))))
def health_view():
    v=JOBS.view(); m_=v['memory']
    warn=[]
    if m_.get('free_mb') is not None and m_['free_mb']<HLT.LOW_MB:
        cf_=m_.get('commit_free_mb')
        warn.append(f"נשארו רק {m_['free_mb']:.0f}MB פנויים במחשב (מתוך {m_.get('total_mb') or 0:.0f}MB)."+(f" עבודות כבדות רצות לאט יותר, חלקן מקובץ הדפדוף ({cf_:.0f}MB פנויים בו)." if cf_ and cf_>1500 else " עבודות כבדות נדחות עד שיתפנה זיכרון."))
    if OTHERS['list']: warn.append('פועל במחשב עוד בוט: '+'; '.join(f"גרסה {x['version']} ({x['folder']}, פורט {x['port']})" for x in OTHERS['list']))
    for j_ in v['jobs'].values():
        if j_.get('cause') and (j_.get('last_fail') or '')>(j_.get('last_ok') or ''): warn.append(f"{j_['label']}: {j_['cause']} ({j_['last_fail']})")
    return dict(v,others=OTHERS['list'],others_t=OTHERS['t'],warnings=warn,version=PKG)
def ledger_paths(): return {k:v[0] for k,v in ACC.items()}
def live_state():
    if LVB is None: return {}
    try:
        with LVB.lock: return json.loads(json.dumps(LVB.st,default=str))
    except Exception: return {}
def orders_view():
    rows=TL.orders_ledger(HOME,ledger_paths(),live_state(),W6.EXCHANGES.get(EXCH),EXCH)
    try:                                                     # 8.1: the archive and the exchange's history on every pair
        if LVB: rows+=TL.live_extra_rows(LVB.dir,[r_.get('id') for r_ in rows if r_.get('src')=='אמיתי'])
        try: rows+=harvest_shadow_rows()
        except Exception: pass
        rows+=margin_paper_rows()
    except Exception: log('orders extra',traceback.format_exc()[-300:])
    for n_,b_ in list(ACCTS.items()):                       # 7.8: the other spot accounts' orders, marked with the account
        if n_=='main': continue
        try:
            with b_.lock: st_=json.loads(json.dumps(b_.st,default=str))
            for r_ in TL.orders_ledger(HOME,{},st_,None,EXCH):
                if r_.get('src')=='אמיתי': r_['acct']=f"{r_['acct']} · {b_.label}"; r_['acct_key']='real_'+n_; rows.append(r_)
        except Exception: log('orders',n_,traceback.format_exc()[-200:])
    rows.sort(key=lambda r_: r_.get('t') or '',reverse=True)
    return dict(rows=rows,exchange=EXCH,made=dt.datetime.now(dt.timezone.utc).isoformat()[:19],version=PKG,accounts=[dict(name=a['name'],label=a['label'],kind=a['kind']) for a in ACM.list()])
def harvest_shadow_rows():
    """8.1: the range-harvest shadow ladder's paper lots as order rows (buy at the level, sell at the target), per spot account."""
    out=[]
    for n_,b_ in list(ACCTS.items()):
        S_=((b_.st.get('harvest') or {}).get('shadow')) or {}
        fmt=lambda x:dt.datetime.fromtimestamp(float(x),dt.timezone.utc).strftime('%Y-%m-%d %H:%M') if isinstance(x,(int,float)) else str(x or '')[:16]
        for c in S_.get('closed') or []:
            out.append(dict(src='צל',acct=f'קציר טווח (צל) · {b_.label}',acct_key='hv_shadow_'+n_,t=fmt(c.get('t0')),part='קציר טווח',side='קנייה',type='limit',price=round(c['ent'],2),qty=None,usd=round(c.get('amt') or 0,2),filled=None,fee=None,fee_est=True,status='בוצעה',id=f"hvs{n_}#{c['id']}b",note='מנה על נייר במחירי CEX.IO'))
            out.append(dict(src='צל',acct=f'קציר טווח (צל) · {b_.label}',acct_key='hv_shadow_'+n_,t=fmt(c.get('t1')),part='קציר טווח',side='מכירה',type='limit',price=round(c['exit'],2),qty=None,usd=round((c.get('amt') or 0)+(c.get('usd') or 0),2),filled=None,fee=None,fee_est=True,status='בוצעה',id=f"hvs{n_}#{c['id']}s",note=f"רווח {c['pnl']*100:+.2f}%"))
        for l in S_.get('lots') or []:
            out.append(dict(src='צל',acct=f'קציר טווח (צל) · {b_.label}',acct_key='hv_shadow_'+n_,t=fmt(l.get('t')),part='קציר טווח',side='קנייה',type='limit',price=round(l['ent'],2),qty=round(l['q'],8),usd=round(l['amt'],2),filled=round(l['q'],8),fee=None,fee_est=True,status='בוצעה',id=f"hvs{n_}#{l['id']}b",note=f"מנה פתוחה, יעד {l['tp']:,.1f}$"))
    return out
def margin_paper_rows():
    """8.1: the margin accounts' paper trades in the same list."""
    out=[]
    for n_,mb in list(MARG.items()):
        for i,t_ in enumerate(((mb.st.get('paper') or {}).get('trades')) or []):
            out.append(dict(src='נייר',acct=f'מרג\'ין (נייר) · {mb.label}',acct_key='margin_'+n_,t=str(t_.get('t'))[:16],part='מרג\'ין',side=t_.get('side'),type='',price=t_.get('px'),qty=t_.get('btc'),usd=round(float(t_.get('btc') or 0)*float(t_.get('px') or 0),2),filled=t_.get('btc'),fee=None,fee_est=True,status='בוצעה',id=f'm{n_}#{i}',note=t_.get('why') or ''))
    return out
def accounts_view():
    out=[]
    for a in ACM.list():
        if a['kind']=='spot':
            b_=ACCTS.get(a['name']); st_=(b_.status or {}) if b_ else {}
            out.append(dict(a,mode=(b_.st.get('mode') if b_ else None),equity=st_.get('equity'),pnl_pct=st_.get('pnl_pct'),dial=b_.dial() if b_ else None,running=b_ is not None,key=((st_.get('keys') or {}).get('key')) if b_ else None))
        else:
            mb=MARG.get(a['name']); out.append(dict(a,stage=(mb.st.get('stage') if mb else None),running=mb is not None,paper=((mb.st.get('paper') or {}).get('now')) if mb else None))
    return dict(accounts=out,limit=8)
def _csvcount(p):
    try: return max(sum(1 for _ in open(p,encoding='utf-8'))-1,0)
    except Exception: return None
PERF_C={}
def perf():
    if PERF_C.get('t',0)>time.time()-30: return PERF_C['o']
    t0_=time.time(); pt_=bool(ES('panels_truth',True)); pe_={}
    def pp_(k_,fn_,d_=None):
        """V0.11 stage 1 (FB-9, engine_safety.panels_truth): one part of the page. A part that raises is kept with its cause (pe_, shown in its
        table) and the rest is built; stage 0 (off): the exception ends perf() and /api/perf answers {'error'}, every table headers only."""
        if not pt_: return fn_()
        try: return fn_()
        except Exception as e_: pe_[k_]=f'{HLT.Heavy.cause(e_)} ({type(e_).__name__}: {str(e_)[:100]})'; log('perf '+k_,traceback.format_exc()[-300:]); return d_
    tl_=[t0_]; tm_=[]
    def tk_(he_):
        """V0.11 stage 1 (FB-9): how long each part of this page took (o['build_parts'], the slowest on the page): the field's '/perf tables
        headers only' could not be traced here; the page now says when its answer is late, and this shows which part made it late"""
        n_=time.time(); tm_.append((he_,round(n_-tl_[0],2))); tl_[0]=n_
    snap=pp_('snapshot',snapshot,{}); sysi=pp_('system',sysinfo,{}); acc=[]; tk_('מצב הבוט')
    for k,(led,lg,col,desc) in ACC.items():
        st_=None
        try:
            g=TL.daily_from_csv(lg,col)
            if g is not None and len(g)>=2: st_=TL.series_stats(list(g[col].values),list(g['hold'].values) if 'hold' in g else None,per_year=365,px=list(g['px'].values) if g['px'].notna().all() else None)
        except Exception: pass
        a_=snap.get(k) if isinstance(snap.get(k),dict) else {}
        acc.append(dict(key=k,name=TL.PAPER_NAMES.get(k,k),desc=desc,value=a_.get('value'),bot_pct=a_.get('bot_pct'),hold_pct=a_.get('hold_pct'),exposure=a_.get('exposure'),stats=st_,trades=_csvcount(led)))
    tk_('חשבונות הנייר'); real=dict(mode=None)
    lv=LVB.status if LVB is not None else {}
    try:
        import pandas as pd_
        eqp=f'{HOME}/state/live/equity.csv'
        if os.path.exists(eqp):
            e_=pd_.read_csv(eqp); e_=e_[e_.equity>0]
            if len(e_)>=2:
                e_['t']=pd_.to_datetime(e_.t,unit='s',utc=True); d_=e_.set_index('t').resample('D').last().dropna(subset=['equity'])
                hold_=list((d_.start_equity.iloc[0]*d_.price/d_.price.iloc[0]).values)
                real['stats']=TL.series_stats(list(d_.equity.values),hold_,per_year=365,px=list(d_.price.values))
                days_=(e_.t.iloc[-1]-e_.t.iloc[0]).total_seconds()/86400; v100=float(e_.equity.iloc[-1]/e_.start_equity.iloc[-1]*100)
                real['expect_now']=dict(days=round(days_,1),value_per100=round(v100,1),**TL.expect_at(days_))
                cv=(LVB.curves or {}) if LVB else {}
                try:
                    d0_=floors_days(LVB,days_); h_=LV.floor_at((cv.get('halt') or {}).get('curve'),d0_); w_=LV.floor_at((cv.get('warn') or {}).get('curve'),d0_)
                    real['expect_now'].update(halt=None if h_ is None else round(h_*100,1),warn=None if w_ is None else round(w_*100,1))
                except Exception: pass
        tp=f'{HOME}/state/live/history_twin.csv'
        if os.path.exists(tp):
            t_=pd_.read_csv(tp,parse_dates=['t']).set_index('t').resample('D').last().dropna()
            real['twin']=[dict(t=str(i)[:10],twin=round(float(r.twin),2),real=round(float(r.real),2)) for i,r in t_.tail(400).iterrows()]
    except Exception: log('perf real',traceback.format_exc()[-300:])
    real.update(mode=lv.get('mode'),equity=lv.get('equity'),pnl_pct=lv.get('pnl_pct'),divergence_pct=lv.get('divergence_pct'),stats_parts=(lv.get('stats') or {}).get('parts') if isinstance(lv.get('stats'),dict) else None,
                totals=(lv.get('stats') or {}).get('total') if isinstance(lv.get('stats'),dict) else None,health=lv.get('health'),fees=lv.get('fees'))
    tk_('החשבון האמיתי'); exe=pp_('execution',lambda: TL.execution_quality(live_state()),{}); tk_('ביצוע הפקודות')
    ph=None
    try:
        ph_=json.load(open(f'{HOME}/state/predictions_history.json',encoding='utf-8'))
        ph=dict(made=ph_.get('made'),dir=[{k:x.get(k) for k in ('h','n','hit','rose','brier','skill_vs_base','skill_vs_coin','verdict')} for x in ph_.get('dir') or []],
                range=[dict(rule=x.get('rule'),set=x.get('set'),since=x.get('since'),windows=x.get('windows'),gap=x.get('gap'),levels=[{k:l.get(k) for k in ('side','prob','n','observed','last365')} for l in x.get('levels') or []]) for x in ph_.get('range') or []],mc=ph_.get('mc'))
    except Exception: pass
    tk_('בדיקת התחזיות'); up=None
    try: up=OPS.uptime(HOME)
    except Exception: pass
    tk_('הזמינות')
    rs=0
    try: rs=sum(1 for _ in open(f'{HOME}/state/restarts.log',encoding='utf-8'))
    except Exception: pass
    def mb(d_):
        t_=0
        for r_,_,fs in os.walk(f'{HOME}/{d_}'):
            for f_ in fs:
                try: t_+=os.path.getsize(os.path.join(r_,f_))
                except OSError: pass
        return round(t_/1e6,1)
    smb_=mb('state'); tk_('גודל state'); dmb_=mb('data'); tk_('גודל data (כולל ההקלטות)')
    sysp=dict(jobs=[dict(pid=k_,name=v_['name'],min=round((time.time()-v_['started'])/60,1)) for k_,v_ in list(TL.JOBS.items())],version=PKG,uptime_h=sysi.get('uptime_h'),uptime=up,restarts=rs,threads=sysi.get('threads'),phase=sysi.get('phase'),error=sysi.get('error'),data_until=sysi.get('data_until'),
              decision_time=S.get('decision_time'),ws=S.get('ws'),mem_mb=TL.proc_mem_mb(),api=(lv.get('health') or {}),state_mb=smb_,data_mb=dmb_,exchange=EXCH,telegram=sysi.get('telegram'),
              history_built_sec=None)
    rec=pp_('rec',lambda: TL.recommendations(dict(system=dict(exchange=EXCH,telegram=sysi.get('telegram'),uptime=up),live=lv,execution=exe,accounts=acc)),[])
    o=dict(made=dt.datetime.now(dt.timezone.utc).isoformat()[:19],version=PKG,accounts=acc,real=real,execution=exe,predictions_live=pp_('plive',lambda: TL.prediction_quality(f'{HOME}/state/predictions.csv'),[]),
           predictions_history=ph,expect=TL.EXPECT,no_edge=((OPPS.get('o') or {}).get('no_edge') or {}).get('summary') if OPPS.get('o') else None,system=sysp,recommendations=rec,research=TL.ROUND8,paper_fees=dict(exchange=EXCH,**(W6.EXCHANGES.get(EXCH) or {})),real_fees=lv.get('fees'))
    if ES('panels_truth',True):
        # V0.11 stage 1 (FB-9): why a table of this page is empty and when it fills (stage 0 showed the headers only)
        w_={}
        if not real.get('stats_parts'): w_['parts']='אין עדיין עסקאות בחשבון האמיתי'+(f" (מצב החשבון: {real.get('mode') or 'off'})" if real.get('mode')!='live' else '')+': הטבלה מתמלאת מהקנייה או המכירה האמיתית הראשונה'
        if not ph: w_['pdir']=w_['prange']='הבדיקה של התחזיות על ההיסטוריה עוד לא נבנתה: '+_job_he('expect','היא נבנית בעבודה היומית "הציפייה היומית", אחרי סגירת היום (00:00 UTC)')
        if not o.get('predictions_live'): w_['plive']='תחזית נבדקת רק כשמגיע זמנה: התחזיות החיות הראשונות נבדקות יום אחרי שנרשמו (באופק יומי) ועד 30 יום (באופק החודשי)'
        if not acc: w_['acc']='חשבונות הנייר עוד לא נטענו: הם מתחילים אחרי הטעינה הראשונה של ההיסטוריה'
        for k_,t_ in (('rec','ההמלצות'),('plive','התחזיות החיות')):
            if k_ in pe_: w_[k_]=f'{t_} לא חושבו עכשיו: {pe_[k_]}. ינוסה שוב בטעינה הבאה של הדף (כל דקה)'
        tk_('ההמלצות והתחזיות החיות')
        o['why']=w_; o['errors']=pe_; o['build_s']=round(time.time()-t0_,2)       # the parts that failed, and how long this page took to build
        o['build_parts']=sorted(tm_,key=lambda x_: -x_[1])[:4]                    # its slowest parts: [name, seconds]
    PERF_C.update(t=time.time(),o=o); return o
EXPORT_SKIP=('preview','relay','/test','/api/tools','/api/ping','/api/glossary','/api/live','/api/report/','/api/candles','/api/history','/api/tm/')
def export_api_urls(app_dir=None):
    """The GET views the pages read: every fetch('/api/...') in app/*.html, less actions, downloads and views with a token or a cost."""
    import re; d=app_dir or f'{HOME}/app'; out=set()
    for f in os.listdir(d):
        if f.endswith('.html'):
            for u in re.findall(r"fetch\('(/api/[a-zA-Z0-9_/]+)'",open(os.path.join(d,f),encoding='utf-8').read()):
                if not any(x in u for x in EXPORT_SKIP): out.add(u)
    return sorted(out)
def export_extra():
    ex={}
    for nm_,fn_ in (('aggregates',agg_view),('state',lambda:snapshot(True)),('system',sysinfo),('perf',perf),('orders',orders_view),('backups',lambda:TL.list_backups(HOME)),('log_tail',lambda:list(LOGQ)),
                    ('live',lambda:{k_:v_ for k_,v_ in (LVB.status or {}).items() if k_!='keys'} if LVB else {}),('live_state',live_state),('restored',lambda:RESTORED),('opps',opps_view),
                    ('research',lambda:json.load(open(f'{HOME}/app/research.json',encoding='utf-8'))),('data',data_view),('lab',lab_view),('swings',swings_view),('forecasts',forecasts_view),('whynot',whynot),
                    ('accounts',accounts_view),('scorecard',lambda:scorecard_view(fresh=True)),('alerts',lambda:ALR[0].view() if ALR[0] else None),('report_state',lambda:{k_:v_ for k_,v_ in (RPT[0].st if RPT[0] else {}).items() if k_!='lab'}),
                    ('health',health_view),('requirements',requirements_view),('tm_info',lambda:dict(SNAP.info(),last=TMC.get('last'),error=TMC.get('err'))),('board',lambda:BD.build(snapshot(),(LVB.status or {}) if LVB else {},move=mm_board())),
                    ('installs',lambda:dict(installs=UPG.find_installs(HOME),continuity=UPG.continuity(HOME),migrated=MIGRATED)),('missed',lambda:MS.load(HOME)),('tm_future',tm_future),
                    ('spot_accounts',lambda:{n_:{k_:v_ for k_,v_ in (b_.status or {}).items() if k_!='keys'} for n_,b_ in ACCTS.items()}),('margin_accounts',lambda:{n_:{k_:v_ for k_,v_ in (m_.status or {}).items() if k_!='keys'} for n_,m_ in MARG.items()})):
        try: ex[nm_]=jclean(fn_())
        except Exception as e: ex[nm_]={'error':f'{type(e).__name__}: {e}'}
    # 9.9.9: every view a page of the bot reads (GET), asked from the bot's own server, so a new page is in the export without a list to
    # keep (9.9.8: 38 views by hand; the loop, the factory, learning, errors, the registry, the scenario engine and 20 more were missing)
    try:
        for u_ in export_api_urls():
            nm_='api_'+u_[5:].strip('/').replace('/','_')
            if nm_[4:] in ex: continue
            try: ex[nm_]=json.loads(urllib.request.urlopen(urllib.request.Request(f'http://127.0.0.1:{PORT}{u_}',headers={'User-Agent':'btc-bot-export'}),timeout=30).read().decode('utf-8','replace'))
            except Exception as e: ex[nm_]={'error':PRV.cut(f'{type(e).__name__}: {e}',200)}
    except Exception as e: ex['api_error']={'error':PRV.cut(f'{type(e).__name__}: {e}',200)}
    try: ex['liveness']=LVW.view()
    except Exception: pass
    for k in ACC:
        try: ex[f'account_{k}']=jclean(account(k))
        except Exception as e: ex[f'account_{k}']={'error':type(e).__name__}
    try:
        with HL:
            for (st_,_),b_ in list(HCACHE.items())[:1]: ex['history_'+st_]=json.loads(b_)
    except Exception: pass
    return ex
def _q(path,key,default=''):
    import urllib.parse as up_
    return (up_.parse_qs(up_.urlparse(path).query).get(key) or [default])[0]
KEYS_PHRASE='מפתחות'
TOKF=f'{HOME}/state/token.txt'
def page_html(k):
    """9.9.3 (audit I1/Z14, plan item 0.10): a page with this run's token in <meta name="bot-token"> (the pages read it there; 9.9.1/9.9.2
    gave it to any GET of /api/live/token). The Host and Sec-Fetch guards stay: another site's page cannot read this one."""
    b_=open(f'{HOME}/app/{k}.html','rb').read(); m_=f'<meta name="bot-token" content="{TOKEN}">'.encode()
    return b_.replace(b'<head>',b'<head>'+m_,1) if b'<head>' in b_ else m_+b_
def write_token():
    """The token for local tools of this folder (UPGRADE.cmd stops the running bot with it), written at start; readable only by this user
    where the system allows it."""
    try:
        os.makedirs(f'{HOME}/state',exist_ok=True); AIO.write_bytes(TOKF,TOKEN.encode())
        try: os.chmod(TOKF,0o600)
        except Exception: pass
    except Exception as e_: log('token file',type(e_).__name__)
# V0.11 stage 1, batch F3 (FB-11, engine_safety.view_cache, default on). Field report B: /api/x28, books, scorecard, goal and accounts took 6-22 s
# and /api/bar 6-13 s under load (about 100 ms idle). The server is threaded, but each of these views was computed inside its request, once per
# request, beside the money step: a page's 6 browser connections were taken by them and /api/bar waited behind (viewcache.py has the whole
# cause). Now they come from VC: the route's age limit in seconds below (engine_safety.view_ttl overrides one, view_cache_routes adds GET routes);
# a request waits at most view_budget_s; the computations run in view_workers threads after the money step (at most view_money_wait_s).
# Off: each one computed in its request (stage 0).
VIEWC={'/api/x28':60,'/api/books':120,'/api/scorecard':30,'/api/goal':120,'/api/accounts':10}
def view_cached(route):
    """the age limit of a cached route in seconds, or None (computed in the request, as stage 0)"""
    if not ES('view_cache',True): return None
    try:
        t_=(ES('view_ttl',{}) or {}).get(route)
        if t_ is not None: return float(t_)
        if route in VIEWC: return float(VIEWC[route])
        return 60. if route in (ES('view_cache_routes',[]) or []) else None
    except Exception: return VIEWC.get(route)
VCR={'loop':None}
def view_cache_ignored():
    """V0.11 F3 fix round: engine_safety.view_cache_routes caches routes of the views' list in do_GET (the generic loop, from /api/policy to
    /api/x28) and the two routes wired by hand (/api/accounts, /api/scorecard); any other listed route is answered as before, computed in its
    request. Returns the listed routes that are not cached (sysinfo: view_cache_ignored; logged once at start)."""
    try:
        if VCR['loop'] is None:
            src_=open(os.path.abspath(__file__),encoding='utf-8').read(); a_=src_.index("\n            for p_,fn_ in (('/api/policy'")+1; b_=src_.index('\n',a_)
            VCR['loop']=set(RE_.findall(r"\('(/api/[a-zA-Z0-9_/]+)',",src_[a_:b_]))|{'/api/accounts','/api/scorecard'}
        return [r_ for r_ in (ES('view_cache_routes',[]) or []) if r_ not in VCR['loop']]
    except Exception: return None
def view_before():
    """in a view's computing thread: after the money step (at most view_money_wait_s), at a low priority"""
    w_=float(ES('view_money_wait_s',120) or 0)
    if w_>0: HLT.money_wait(w_,step_only=True)      # F3 fix round: the step itself, not the executors' apply after it (research waits for that)
    HLT._low_priority(True)
VC=VCH.ViewCache(log=lambda *a: log(*a),workers=int(ES('view_workers',2) or 2),before=view_before)
try:
    if view_cached('/api/x28') is not None and view_cache_ignored(): log('view cache: engine_safety.view_cache_routes lists routes it cannot cache (computed in the request)',view_cache_ignored())
except Exception: pass
class H(BaseHTTPRequestHandler):
    def log_message(self,*a): pass
    def setup(self):
        self.t_acc=ACC_T.pop(id(self.request),None)          # V0.11 F3 fix round: when the server accepted this connection (Srv.process_request)
        if len(ACC_T)>2000: ACC_T.clear()
        return super().setup()
    def _guard_ok(self,api=True):
        """9.9.2 (audit, stage 0.10): requests must name this computer in Host (a web page that re-points its own name to 127.0.0.1,
        'DNS rebinding', sends its own name and is refused), and a browser request that another site started (Sec-Fetch-Site cross-site
        or same-site) gets no API answer. The bot's own pages send same-origin; a local program sends no such header."""
        h=(self.headers.get('Host') or '').strip().lower(); p_=str(S.get('port') or PORT)
        if h and h not in (f'127.0.0.1:{p_}',f'localhost:{p_}','127.0.0.1','localhost'): return False
        if api and (self.headers.get('Sec-Fetch-Site') or '').lower() in ('cross-site','same-site'): return False
        return True
    def send_(self,b,ct,extra=None):
        if self.command=='POST' and ES('view_cache',True): VC.invalidate()     # V0.11 F3 (FB-11): what the POST changed is computed again before a view is fresh
        self.send_response(200); self.send_header('Content-Type',ct); self.send_header('Cache-Control','no-store')
        for k,v in (extra or {}).items(): self.send_header(k,v)
        self.end_headers(); self.wfile.write(b)
    def view_(self,route,fn,J,jt,err=None):
        """V0.11 stage 1, batch F3 (FB-11): a heavy view from the view cache (viewcache.py): fresh within its age limit, else the last value at once
        (stale, with its age) while it is computed again in the background; a request waits at most engine_safety.view_budget_s for a view that
        has no value yet (the bot's own export and snapshot: view_budget_export_s). "_view" in the answer says its age and state."""
        ex_=(self.headers.get('User-Agent') or '')=='btc-bot-export'
        bud_=float(ES('view_budget_export_s',25) if ex_ else ES('view_budget_s',2.) or 0)
        b_,m_=VC.get(self.path,lambda: J(fn()),view_cached(route),bud_,err_body=err)
        if b_ is None: b_=J(dict(ok=False,computing=True,why='התצוגה מחושבת ברקע (עבודה כבדה) ותופיע בעוד רגע; הדף מתעדכן לבד.'+(f' הניסיון הקודם נכשל: {m_["error"]}' if m_.get('error') else '')))
        return self.send_(VCH.splice(b_,m_),jt,{'X-View-State':str(m_.get('state')),'X-View-Age':str(m_.get('age_s'))})
    def do_GET(self):
        J=lambda o:json.dumps(jclean(o),ensure_ascii=False,allow_nan=False,default=lambda x:x.item() if hasattr(x,'item') else str(x)).encode(); jt='application/json; charset=utf-8'; ht='text/html; charset=utf-8'
        try:
            if not self._guard_ok(api=self.path.startswith('/api/')): self.send_response(403); self.end_headers(); return
            if self.path.startswith('/favicon'): self.send_response(204); self.end_headers(); return
            if self.path.startswith('/api/bar'):                  # 8.1: the top bar of every page (price, connection, real account, harvest)
                st_=(LVB.status or {}) if LVB else {}
                r_=self.send_(J(dict(price=S.get('price'),ws=S.get('ws'),phase=S.get('phase'),version=PKG.replace('BTC_Bot_Live_v','').replace('.zip',''),mode=st_.get('mode'),equity=st_.get('equity'),pnl_pct=st_.get('pnl_pct'),
                                         harvest=((st_.get('harvest') or {}).get('mode')),jobs=JOBS.running,**({'alerts':OB.banner()} if ES('alert_outbox',True) else {}),**({'config_note':CFL.say(CONFNOTE)} if CFL.say(CONFNOTE) else {}))),jt)
                if getattr(self,'t_acc',None) is not None: bar_latency_note(self.t_acc)      # V0.11 F3 fix round (FB-11): accepted -> answered
                return r_
            if self.path.startswith('/api/outbox'): return self.send_(J(alerts_view()),jt)            # V0.11 F4 (FB-15): the phone channel, the outbox, the backups
            if self.path.startswith('/api/ping'): return self.send_(J({'bot':'BTC_Bot_Live','version':PKG,'port':S.get('port'),'started':STARTED,'home_id':HLT.home_id(HOME),'folder':os.path.basename(HOME.rstrip('/\\'))}),jt)          # V0.11 fix round FIND (S2D-D7): its last folder only; the one above it can be the owner's own name
            if self.path.startswith('/api/state'): return self.send_(J(snapshot('h=1' in self.path)),jt)
            if self.path.startswith('/api/system'): return self.send_(J(sysinfo()),jt)
            if self.path.startswith('/api/history_all'): return self.send_(J(hist_all_get(_q(self.path,'start') or '2016-01-01')),jt)
            if self.path.startswith('/api/candles'): return self.send_(J(candles_view(_q(self.path,'tf') or '15m',_q(self.path,'from'),_q(self.path,'to'))),jt)
            if self.path.startswith('/api/history'):
                st_=self.path.split('start=')[1][:10] if 'start=' in self.path else '2012-01-01'; b=hist_get(st_)
                if b is None: return self.send_(J({'error':'הבוט עדיין מכין את הנתונים. נסה שוב בעוד דקה.'}),jt)
                return self.send_(b,jt)
            if self.path.startswith('/api/accounts'):
                if view_cached('/api/accounts'): return self.view_('/api/accounts',accounts_view,J,jt,err=lambda e_: J({'error':f'{type(e_).__name__}'}))      # V0.11 F3 (FB-11)
                return self.send_(J(accounts_view()),jt)
            if self.path.startswith('/api/account'): return self.send_(J(account(self.path.split('name=')[1][:4].strip('&') if 'name=' in self.path else 'v7')),jt)
            if self.path.startswith('/api/diagnostics'):
                s_=snapshot(); [s_.pop(k,None) for k in ('history','ranges','plan','scoreboard','self_review')]
                if LVB is not None: s_['live']={k_:v_ for k_,v_ in (LVB.status or {}).items() if k_ not in ('keys',)}
                o=dict(created=dt.datetime.now(dt.timezone.utc).isoformat()[:19],system=sysinfo(),state=s_)
                b=(scrub_v1 if EN('privacy')=='off' else lambda t_: prv_leave('views/diagnostics.json',t_))(json.dumps(jclean(o),ensure_ascii=False,indent=1,allow_nan=False,default=lambda x:x.item() if hasattr(x,'item') else str(x))).encode()      # V0.11 S2D fix round (X6): the account's part inside it too
                return self.send_(b,jt,{'Content-Disposition':f'attachment; filename="btc_bot_diagnostics_{dt.datetime.now().strftime("%Y%m%d_%H%M")}.json"'})
            if self.path.startswith('/api/orders'): return self.send_(J(orders_view()),jt)
            if self.path.startswith('/api/perf'): return self.send_(J(perf()),jt)
            if self.path.startswith('/api/opps'): return self.send_(J(opps_view()),jt)
            if self.path.startswith('/api/data'): return self.send_(J(data_view()),jt)
            if self.path.startswith('/api/lab'): return self.send_(J(lab_view(_q(self.path,'id') or None)),jt)
            if self.path.startswith('/api/swings'): return self.send_(J(swings_view()),jt)
            if self.path.startswith('/api/forecasts'): return self.send_(J(forecasts_view()),jt)
            if self.path.startswith('/api/whynot'): return self.send_(J(whynot()),jt)
            if self.path.startswith('/api/scorecard'):
                if 'fresh=1' not in self.path and view_cached('/api/scorecard'): return self.view_('/api/scorecard',scorecard_view,J,jt,err=lambda e_: J({'error':f'{type(e_).__name__}'}))      # V0.11 F3 (FB-11)
                return self.send_(J(scorecard_view('fresh=1' in self.path)),jt)
            if self.path.startswith('/api/report/preview'):
                o_=scorecard_view(); return self.send_(J({'text':SCX.report_text(o_,dict(report_extra(SCC.get('snap') or {}),title='תצוגה מקדימה')),'hour':RPT[0].hour if RPT[0] else None}),jt)
            if self.path.startswith('/api/glossary'): return self.send_(open(f'{HOME}/app/glossary.json','rb').read(),jt)
            if self.path.startswith('/help.js'): return self.send_(open(f'{HOME}/app/help.js','rb').read(),'application/javascript; charset=utf-8')
            if self.path.split('?')[0] in ('/ui.css','/ui.js','/charts.js','/x28.js','/auth.js','/consent.js','/vendor/lightweight-charts.js'):      # 8.1: design system and charts, all local (no internet needed)
                f_=self.path.split('?')[0].lstrip('/'); ct_='text/css; charset=utf-8' if f_.endswith('.css') else 'application/javascript; charset=utf-8'
                return self.send_(open(f'{HOME}/app/{f_}','rb').read(),ct_,{'Cache-Control':'max-age=300'})
            if self.path.startswith('/api/tools/backups'): return self.send_(J(TL.list_backups(HOME)),jt)
            if self.path.startswith('/api/tools/backupfile'):
                # 9.9.3 (audit I1/Z14): by GET only the daily automatic backups (no keys); a copy made before a restore holds the keys and
                # is downloaded only by POST with the phrase
                if _q(self.path,'token')!=TOKEN or not str(_q(self.path,'name')).startswith('auto_'): self.send_response(403); self.end_headers(); return
                b_=TL.read_backup_file(HOME,_q(self.path,'name'))
                if b_ is None: self.send_error(404); return
                return self.send_(b_,'application/zip',{'Content-Disposition':f'attachment; filename="{_q(self.path,"name")}"'})
            if self.path.startswith('/api/tools/backup'):
                keys_=_q(self.path,'keys')=='1'
                if keys_: self.send_response(403); self.end_headers(); return          # 9.9.3 (audit I1/Z14): a backup with keys only by POST with the phrase
                b_,m_=TL.make_backup(HOME,PKG,include_keys=keys_); log('backup downloaded',m_['files'],'files',round(len(b_)/1e6,2),'MB','with keys' if keys_ else 'without keys')
                fn_=f'BTC_Bot_Backup_{dt.datetime.now().strftime("%Y%m%d_%H%M")}{"_WITH_KEYS" if keys_ else ""}.zip'
                return self.send_(b_,'application/zip',{'Content-Disposition':f'attachment; filename="{fn_}"'})
            if self.path.startswith('/api/tools/unified'):                 # 9.9.24: the unified snapshot as one ZIP, built now, with its completeness check
                sn_=unified_job(); b_=UNI.zip_bytes(HOME,sn_,scrubber()); log('unified snapshot',len(sn_.get('views') or {}),'views','complete' if sn_.get('ok') else f"missing {sn_['completeness']['n_missing']}",round(len(b_)/1e6,2),'MB')
                return self.send_(b_,'application/zip',{'Content-Disposition':f'attachment; filename="BTC_Bot_Unified_Snapshot_{dt.datetime.now().strftime("%Y%m%d_%H%M")}.zip"'})
            if self.path.startswith('/api/tools/export'):
                b_,m_=TL.export_for_claude(HOME,PKG,scrubber(),export_extra()); log('export for Claude',m_['files'],'files',m_['mb'],'MB')
                return self.send_(b_,'application/zip',{'Content-Disposition':f'attachment; filename="BTC_Bot_for_Claude_{dt.datetime.now().strftime("%Y%m%d_%H%M")}.zip"'})
            if self.path.startswith('/api/live/token'): self.send_error(404); return       # 9.9.3 (audit I1/Z14): the token is not served by GET; the pages carry it
            if self.path.startswith('/api/health'): return self.send_(J(health_view()),jt)
            if self.path.startswith('/api/safety'): return self.send_(J(safety_view()),jt)              # 9.9.3 batch C5: the page 'בטיחות וסיכון'
            if self.path.startswith('/api/analog'): return self.send_(J(ANG_view(full=True)),jt)         # 9.9.3 batch C5: the page 'מצבים דומים' (context only)
            if self.path.startswith('/api/missed'): return self.send_(J(MS.load(HOME,_q(self.path,'day') or None)),jt)
            if self.path.startswith('/api/requirements'): return self.send_(J(requirements_view()),jt)
            if self.path.startswith('/api/tm/'):
                a_=self.path.split('/api/tm/')[-1].split('?')[0]; num=lambda k,d=None:(float(_q(self.path,k)) if _q(self.path,k) not in ('',None) else d)
                if a_=='info': return self.send_(J(dict(SNAP.info(),days=SNAP.days()[-120:],last=TMC.get('last'),error=TMC.get('err'),house=TMC.get('house'),now=int(time.time()))),jt)
                if a_=='at': return self.send_(J(tm_at(int(num('t',time.time())))),jt)
                if a_=='compare':
                    A_=tm_at(int(num('a'))); B_=tm_at(int(num('b'))); return self.send_(J(dict(SN.compare(A_,B_),a_source=A_.get('source'),b_source=B_.get('source'))),jt)
                if a_=='range':
                    t1=int(num('t1',time.time())); t0=int(num('t0',t1-86400)); t0=max(t0,t1-31*86400)
                    kinds=tuple((_q(self.path,'kinds') or 'm,e').split(','))
                    rows_=SNAP.range(t0,t1,kinds=kinds,acct=_q(self.path,'acct') or None,every=int(num('every',1)))
                    return self.send_(J(dict(rows=rows_[-3000:],n=len(rows_))),jt)
                if a_=='csv':
                    t1=int(num('t1',time.time())); t0=int(num('t0',t1-86400)); t0=max(t0,t1-31*86400)
                    b_=SN.to_csv(SNAP.range(t0,t1,acct=_q(self.path,'acct') or None,every=int(num('every',1)))).encode('utf-8')
                    return self.send_(b_,'text/csv; charset=utf-8',{'Content-Disposition':f'attachment; filename="btc_bot_timemachine_{time.strftime("%Y%m%d_%H%M",time.gmtime(t0))}.csv"'})
                if a_=='future': return self.send_(J(tm_future()),jt)
                if a_=='whatif':
                    x_=num('x'); t_=num('t')
                    base=snap_payload() if t_ is None else tm_at(int(t_))
                    return self.send_(J(SN.what_if(base,float(x_))) if x_ else J({'error':'חסר מחיר'}),jt)
                if a_=='board':
                    s_=snapshot(); return self.send_(J(BD.build(s_,(LVB.status or {}) if LVB else {},move=mm_board())),jt)
                return self.send_(J({'error':'לא מוכר'}),jt)
            if self.path.startswith('/api/installs'):
                L_=UPG.find_installs(HOME); iv_=installs_view()      # V0.08: the key fingerprints stay inside the bot; the page gets same_key only
                return self.send_(J(dict(installs=[{k_:v_ for k_,v_ in d_.items() if k_!='key_fp'} for d_ in L_],continuity=UPG.continuity(HOME,L_),migrated=MIGRATED,me=dict(version=PKG,folder=os.path.basename(HOME)),
                                         **{k_:iv_.get(k_) for k_ in ('rows','twins','dormant','ask','origin','msgs','checked')})),jt)
            if self.path.startswith('/api/margin'):
                mb=MARG.get(_q(self.path,'acct') or '')
                return self.send_(J(dict(mb.status or {},available=True) if mb else {'available':False,'accounts':[a['name'] for a in ACM.list() if a['kind']=='margin']}),jt)
            if self.path.startswith('/api/consensus'): return self.send_(J(consensus_view()),jt)
            if self.path.startswith('/api/super'): return self.send_(J(super_view()),jt)
            if self.path.startswith('/api/replay'): return self.send_(J(replay_view()),jt)
            if self.path.startswith('/api/multi'): return self.send_(J(multi_view()),jt)
            if self.path.startswith('/api/arena'): return self.send_(J(dict(arena().view(),diversity=diversity_view(),book=arena_book_status())),jt)
            if self.path.startswith('/api/research'): return self.send_(J(dict(research().view(),execlearn=exec_view(),one=one_view())),jt)
            if self.path.startswith('/api/loop'): return self.send_(J(dict(loop_view_auth(),brain=BRN.view(),research=research_verdicts())),jt)
            if self.path.startswith('/api/plan'):
                try: return self.send_(J(plan_view()),jt)
                except Exception as e_: log('plan view',traceback.format_exc()[-400:]); return self.send_(J({'error':f'{type(e_).__name__}: {str(e_)[:160]}'}),jt)
            if self.path.startswith('/api/analyst/preview'): return self.send_(J(analyst_digest()),jt)
            if self.path.startswith('/api/analyst'): return self.send_(J(analyst_view()),jt)
            if self.path.startswith('/api/machine'): return self.send_(J(machine_view()),jt)
            if self.path.startswith('/api/engine9'): return self.send_(J(P9.view()),jt)
            if self.path.startswith('/api/audit'): return self.send_(J(audit_view()),jt)
            if self.path.startswith('/api/future'):
                try: return self.send_(J(dict(future_view(force='fresh=1' in self.path),track=fmap_track()[-60:])),jt)
                except Exception as e_: log('future view',traceback.format_exc()[-400:]); return self.send_(J({'ok':False,'error':f'{type(e_).__name__}: {str(e_)[:160]}'}),jt)
            if self.path.startswith('/api/events'): return self.send_(J(events_view()),jt)
            if self.path.startswith('/api/registry'): return self.send_(J(REG.view(HOME)),jt)
            if self.path.startswith('/api/errors'):
                v_=ERR.view(HOME); v_['shrink_live']=S.get('shrink1d'); v_['predictions_c2']=(S.get('predictions') or {}).get('dir_c2'); return self.send_(J(v_),jt)
            if self.path.startswith('/api/pathwin'):
                try: return self.send_(J(pathwin_view(lambda k_: _q(self.path,k_))),jt)
                except Exception as e_: return self.send_(J({'ok':False,'error':f'{type(e_).__name__}: {str(e_)[:120]}'}),jt)
            for p_,fn_ in (('/api/hist28/candles',hist28_candles),('/api/candlex',candlex_view),('/api/measure/frame',measure_frame_view)):      # 9.9.24: views that take a frame and a moment
                if self.path.startswith(p_):
                    try: return self.send_(J(fn_(lambda k_: _q(self.path,k_))),jt)
                    except Exception as e_: log('9.9.24 view',p_,traceback.format_exc()[-300:]); return self.send_(J({'ok':False,'error':f'{type(e_).__name__}: {str(e_)[:160]}'}),jt)
            if self.path.startswith('/api/rules?'): return self.send_(J(rules_view(_q(self.path,'acct') or None)),jt)      # V0.11 stage 1 (P58 fix round): the rules of another account
            for p_,fn_ in (('/api/policy',policy_view),('/api/rules',rules_view),('/api/goalcards',goalcards_view),('/api/modules',modules_api),('/api/trail',trail_view),('/api/allhz',ahz_view),('/api/horizons',horizons_view),('/api/liqmap',liq_view),('/api/books',books_view),('/api/tfsim',tfsim_view),('/api/family_split',family_split_view),('/api/factory',factory_view),('/api/ranges',ranges_view),('/api/targets',targets_view),('/api/playbook',playbook_view),('/api/stress',stress_view),('/api/learning',learning_view),('/api/liveness',lambda: LVW.view()),('/api/execution',execution_view),('/api/ready',ready_view),('/api/hist28',hist28_view),('/api/measure',measure_view),('/api/gap',gap_view),('/api/lessons',lessons_view),('/api/influence',influence_view),('/api/goal',goal_view),('/api/lineage',lineage_view),('/api/startup_audit',startup_audit),('/api/control',control_view),('/api/security',security_view),('/api/switches',safety_switches_view),('/api/aisuper',lambda: AISUP.view()),('/api/capital',capital_view),('/api/governance',gov_view),('/api/l4',lambda: LOOP.l4_view()),('/api/trials',trials_view),('/api/costs_week',costs_week_view),('/api/frozen',frozen_view),('/api/slo',slo_view),('/api/verdicts',verdicts_view),('/api/magnitude',magnitude_view),('/api/attrib',attrib_view),('/api/models',models_view),('/api/basepoint',basepoint_view),('/api/stamp',stamp_view),('/api/unified',unified_view),('/api/x28',x28_view)):
                if self.path.startswith(p_):
                    if view_cached(p_): return self.view_(p_,fn_,J,jt,err=lambda e_: J({'ok':False,'error':f'{type(e_).__name__}'}))      # V0.11 F3 (FB-11): x28, books, goal
                    try: return self.send_(J(fn_()),jt)
                    except Exception as e_: log('9.9 view',p_,traceback.format_exc()[-300:]); return self.send_(J({'ok':False,'error':f'{type(e_).__name__}'}),jt)
            if self.path.startswith('/api/portfolio'):
                v_=PMG.view(HOME); v_['state']=S.get('portfolio'); return self.send_(J(v_),jt)
            if self.path.startswith('/api/steps'):
                return self.send_(J(steps_view()),jt)
            if self.path.startswith('/api/scen'):
                try: return self.send_(J(SCN.view() if SCN is not None else {'ok':False,'error':'מנוע התרחישים כבוי (scen.enabled)'}),jt)
                except Exception as e_: log('scenario view',traceback.format_exc()[-400:]); return self.send_(J({'ok':False,'error':f'{type(e_).__name__}: {str(e_)[:160]}'}),jt)
            if self.path.startswith('/api/timeframes'):
                try: return self.send_(J(tf_view(force='fresh=1' in self.path)),jt)
                except Exception as e_: log('timeframes view',traceback.format_exc()[-400:]); return self.send_(J({'ok':False,'error':f'{type(e_).__name__}: {str(e_)[:160]}'}),jt)
            if self.path.startswith('/api/aibrain/relay'): return self.send_(J(AIB.relay_prompt(ai_ctx())),jt)
            if self.path.startswith('/api/aibrain/preview'): return self.send_(J(AIB.digest(ai_ctx())),jt)
            if self.path.startswith('/api/aibrain'):
                v_=AIB.view(float(S.get('price') or 0) or None); v_['loop_verdict']=(LOOP.st.get('verdicts') or {}).get('ai'); v_['rules']=[h_ for h_ in ANA.st['hypotheses'] if h_.get('source') in ('מוח AI','אתה (כלל)')][-40:][::-1]
                v_['features']=RT.FEATS; v_['book']=AIB.st.get('book',[]); px_=float(S.get('price') or 0) or None
                v_['local']={k_:AIL.view(px_).get(k_) for k_ in ('value','perf','record','decisions','calibration','plans','next_at')}; return self.send_(J(v_),jt)
            if self.path.startswith('/api/live'):
                b_=bot_of(self.path)
                return self.send_(J(dict(b_.status or {},available=True,plan_t=(b_.plan or {}).get('t'),gov_harvest=gov_of('harvest_real:'+b_.name),move=live_move(b_),**({'hv_gate':hv_gate_view(b_)} if b_._hv_gate_on() else {}),accounts=[dict(name=a['name'],label=a['label'],kind=a['kind']) for a in ACM.list()]) if b_ else {'available':False,'accounts':[dict(name=a['name'],label=a['label'],kind=a['kind']) for a in ACM.list()]}),jt)
            pth=self.path.split('?')[0].split('#')[0]
            for k in ('monitor','history','accounts','live','orders','perf','help','tools','opps','data','lab','swings','forecasts','scorecard','timemachine','missed','requirements','plan','loop','ai','machine','engine9','audit','future','registry','errors','timeframes','portfolio','steps','factory','targets','playbook','risk','learning','ready','safety','analog','scenarios')+('hist28','candlex','measure','gap','lessons','unified')+('control',)+('rules',):
                if pth=='/'+k or pth.startswith('/'+k+'/') or pth=='/'+k+'.html': return self.send_(page_html(k),ht)
            if pth=='/' or pth.startswith('/index'): return self.send_(page_html('index'),ht)
            self.send_error(404)
        except (BrokenPipeError,ConnectionAbortedError,ConnectionResetError): pass     # 9.9.4: the browser closed the page before the answer (Windows: WinError 10053)
        except Exception as e:
            log('http',traceback.format_exc()[-400:])
            try: self.send_(J({'error':f'{type(e).__name__}'}),jt)
            except Exception: pass
    def do_POST(self):
        J=lambda o:json.dumps(jclean(word_note(o)),ensure_ascii=False,allow_nan=False,default=str).encode(); jt='application/json; charset=utf-8'
        LWT.ended=[]          # V0.11 last checks (S2E-E1): the waiting requests that this click ends (gov_cancel), for its answer (word_note)
        try:
            if not self._guard_ok(): self.send_response(403); self.end_headers(); return
            org=self.headers.get('Origin') or ''; okorg=(not org) or org in (f'http://127.0.0.1:{S.get("port")}',f'http://localhost:{S.get("port")}')
            if self.path.startswith('/api/tools/restore'):
                if not okorg or self.headers.get('X-Bot-Token')!=TOKEN or (self.headers.get('Content-Type') or '') not in ('application/zip','application/x-zip-compressed','application/octet-stream'): self.send_response(403); self.end_headers(); return
                n=int(self.headers.get('Content-Length') or 0)
                if n<=0 or n>TL.MAX_RESTORE: return self.send_(J({'ok':False,'error':'גודל קובץ לא תקין'}),jt)
                buf=bytearray()
                while len(buf)<n:
                    ch=self.rfile.read(min(1<<20,n-len(buf)))
                    if not ch: break
                    buf+=ch
                r=TL.stage_restore(HOME,bytes(buf))
                if r.get('ok'):
                    try:
                        for b__ in list(ACCTS.values()):
                            if b__.st.get('mode')=='live': b__.set_mode('off'); r['live_turned_off']=True
                        for m__ in list(MARG.values()):
                            if m__.st.get('stage')=='live': m__.set_stage('read'); r['live_turned_off']=True
                    except Exception: pass
                    log('restore staged',r['info'].get('manifest',{}).get('created'),r['info'].get('files'),'files; restarting to apply')
                    threading.Timer(2.,lambda: orderly_exit(5,'שחזור')).start()
                return self.send_(J(r),jt)
            if self.path.startswith('/api/lineage/import'):        # V0.03: a backup or export zip whose history is added at the next start (nothing here is replaced)
                if not okorg or self.headers.get('X-Bot-Token')!=TOKEN or (self.headers.get('Content-Type') or '') not in ('application/zip','application/x-zip-compressed','application/octet-stream'): self.send_response(403); self.end_headers(); return
                n=int(self.headers.get('Content-Length') or 0)
                if n<=0 or n>TL.MAX_RESTORE: return self.send_(J({'ok':False,'error':'גודל קובץ לא תקין'}),jt)
                buf=bytearray()
                while len(buf)<n:
                    ch=self.rfile.read(min(1<<20,n-len(buf)))
                    if not ch: break
                    buf+=ch
                r=LIN.stage_zip(HOME,bytes(buf))
                if r.get('ok'): log('lineage import staged',r.get('name')); threading.Timer(2.,lambda: orderly_exit(5,'איחוד היסטוריה')).start()
                return self.send_(J(dict(r,restart=bool(r.get('ok')))),jt)
            if not okorg or self.headers.get('X-Bot-Token')!=TOKEN or 'application/json' not in (self.headers.get('Content-Type') or ''): self.send_response(403); self.end_headers(); return
            n=int(self.headers.get('Content-Length') or 0); b=json.loads(self.rfile.read(min(n,20000)) or b'{}') if n else {}
            if self.path.startswith('/api/alerts/setup'): return self.send_(J(tg_setup(b.get('token'),b.get('chat_id'))),jt)       # V0.11 F4 (FB-15)
            if self.path.startswith('/api/alerts/test'):
                ok_,er_=tg_now('בדיקה: ההתראות של בוט הביטקוין מגיעות לטלפון.')
                if ES('alert_outbox',True): OB.mark(ok_,er_)
                n_=OB.pump(force=True,limit=OBX.FORCE_MAX) if ok_ and ES('alert_outbox',True) else 0      # F4 fix round: a few here, the rest by the loop (paced)
                if ok_ and ES('alert_outbox',True): OBW.set()
                return self.send_(J(dict(ok=bool(ok_),error=None if ok_ else (er_ or 'לא נשלח'),delivered=n_,left=len(OB.st['unsent']) if ES('alert_outbox',True) else 0)),jt)
            if self.path.startswith('/api/safety/risk_run'):                 # 9.9.3 batch C5: the Risk Authority on demand (also into the plans already there)
                o_=risk_run(float(S.get('price') or 0) or None,CYC.get('dq'),on_demand=True); return self.send_(J(dict(ok=o_ is not None,result=o_)),jt)
            if self.path.startswith('/api/lessons/'):                        # 9.9.24: the error loop's switches. A click is enough (the user's decision): no phrase
                a_=self.path.split('/api/lessons/')[-1].split('?')[0]; lp_=x28_loop()
                if a_=='mode': r_=lp_.set_mode(str(b.get('mode') or ''),by='user')
                elif a_=='promote': r_=lp_.promote(str(b.get('id') or ''),by='user')
                elif a_=='off': r_=lp_.off(str(b.get('id') or ''),by='user')
                elif a_=='on': r_=lp_.on(str(b.get('id') or ''),by='user')
                elif a_=='seen': r_=lp_.seen()
                else: r_=dict(ok=False,error='פעולה לא מוכרת')
                if r_.get('ok') and a_=='off': last_word('main',act='lesson_off',only=lambda k_,p_: k_=='authority:lesson:'+str(b.get('id') or ''))          # V0.11 last checks (S2E-E1)
                if r_.get('ok') and a_=='mode' and b.get('mode')=='c': last_word('main',act='lessons_shadow')
                x28_extra(force=True); log('lessons',a_,str(b.get('id') or b.get('mode') or '')[:20],r_.get('ok')); return self.send_(J(dict(r_,applies='בנר הבא (עד 5 דקות)')),jt)
            if self.path.startswith('/api/hist28/run'):                      # 9.9.24: one of the jobs of 9.9.24 now, through the same line as its scheduled run
                j_=str(b.get('job') or ''); fn_=dict(hist28=hist28_job,hist28_verify=hist28_verify_job,measure28=measure28_job,learn28=learn28_job,gap28=gap28_job,lessons28=lessons28_job,research28=research28_job,unified28=unified_job).get(j_)
                if j_=='daily': threading.Thread(target=x28_daily,name='x28_daily_ask',daemon=True).start(); return self.send_(J({'ok':True,'started':True,'job':j_}),jt)
                if fn_ is None: return self.send_(J({'ok':False,'error':'עבודה לא מוכרת'}),jt)
                JOBS.thread(j_,fn_,wait=600,tries=0); return self.send_(J({'ok':True,'started':True,'job':j_}),jt)
            if self.path.startswith('/api/safety/risk_reset'): return self.send_(J(RA.reset_peak(str(b.get('group') or 'live'),b.get('confirm'))),jt)
            if self.path.startswith('/api/tools/shutdown'):
                log('stopping on request (upgrade)'); threading.Timer(1.,lambda: orderly_exit(6,'שדרוג')).start(); return self.send_(J({'ok':True}),jt)
            if self.path.split('?')[0] in ('/api/tools/backup','/api/tools/backupfile'):
                # 9.9.3 (audit I1/Z14): a backup that holds the keys: POST, the token, and the phrase typed by the user
                if not consent_ok('backup_keys',b): return self.send_(J({'ok':False,'error':consent_err('backup_keys'),'need_confirm':KEYS_PHRASE}),jt)
                if self.path.split('?')[0]=='/api/tools/backupfile':
                    nm_=str(b.get('name') or ''); b_=TL.read_backup_file(HOME,nm_)
                    if b_ is None: self.send_error(404); return
                    log('saved backup downloaded with the keys (approved)',nm_[:60]); return self.send_(b_,'application/zip',{'Content-Disposition':f'attachment; filename="{os.path.basename(nm_)}"'})
                b_,m_=TL.make_backup(HOME,PKG,include_keys=True); log('backup downloaded',m_['files'],'files',round(len(b_)/1e6,2),'MB','with keys (phrase typed)')
                fn_=f'BTC_Bot_Backup_{dt.datetime.now().strftime("%Y%m%d_%H%M")}_WITH_KEYS.zip'
                return self.send_(b_,'application/zip',{'Content-Disposition':f'attachment; filename="{fn_}"'})
            if self.path.startswith('/api/aisuper/'):                # V0.06: the supervisor: a question, a review now, a proposal to the pre-registration queue
                a_=self.path.split('?')[0].rsplit('/',1)[-1]
                if a_=='ask': return self.send_(J(AISUP.ask(b.get('q'),aisuper_dossier())),jt)
                if a_=='review': return self.send_(J(AISUP.review_now(aisuper_dossier(),'manual')),jt)
                if a_=='promote': return self.send_(J(AISUP.promote(str(b.get('id') or ''))),jt)
                if a_=='cfg':
                    r_=AISUP.set_cfg(**{k_:b.get(k_) for k_ in ('on','tools','triage','budget_usd_month')}); override_note('*','aisuper_cfg',{k_:b.get(k_) for k_ in ('on','tools','triage','budget_usd_month')},r_)
                    return self.send_(J(r_),jt)
                if a_=='prereg': return self.send_(J(AISUP.draft_prereg(str(b.get('id') or ''),aisuper_dossier())),jt)
                return self.send_(J({'ok':False,'error':'פעולה לא מוכרת'}),jt)
            if self.path.startswith('/api/switch_set'):           # V0.06: a safety switch set on the control page (off needs a reason)
                return self.send_(J(safety_switch_set(b)),jt)
            if self.path.startswith('/api/trail/approve'):        # V0.11 stage 1 (MB1A, T4): the owner approves the running code and settings
                return self.send_(J(trail_approve(b)),jt)
            if self.path.startswith('/api/envelope/route'):       # V0.11 stage 2 (S2C, M9): approve, renew or end a real-money route
                return self.send_(J(env_route_set(b)),jt)
            if self.path.split('?')[0] in ('/api/slo/act','/api/security/act'):              # V0.11 stage 2 (S2D): the owner's answers to an alarm and to the security checks
                op_=slo_act if self.path.split('?')[0]=='/api/slo/act' else security_act; r=op_(b); log('operations' if op_ is slo_act else 'security',str(b.get('op'))[:20],'ok' if r.get('ok') else r.get('error')); return self.send_(J(r),jt)
            if self.path.startswith('/api/sleeve/'):              # V0.11 stage 2 (S2C, T1/T5): stop a sleeve, start a stopped one again, answer a harm proposal
                return self.send_(J(sleeve_set(self.path.split('?')[0].rsplit('/',1)[-1],b)),jt)
            if self.path.startswith('/api/module/'):              # V0.11 stage 2 (S2E): a module to shadow or back, the harvest's money, the answer to a proposal
                return self.send_(J(module_set(self.path.split('?')[0].rsplit('/',1)[-1],b)),jt)
            if self.path.startswith('/api/glide/plan'):           # V0.11 stage 2 (S2F, D1.4): the owner's monthly deposit plan (a click; 24 hours when it raises the exposure of a glide that is on)
                return self.send_(J(glide_set(b)),jt)
            if self.path.startswith('/api/rules/set'):            # V0.11 stage 1 (P58): one rule or percentage from the rules page (a click; 24 hours when more aggressive)
                return self.send_(J(rules_set(b)),jt)
            if self.path.startswith('/api/governance/cancel'):       # V0.06: a delayed change that raises risk, cancelled before it applies (lowers risk: at once)
                k_=str(b.get('kind') or ''); r_=gov_cancel(k_,{'live':'בוטל בדף חשבון אמיתי'}.get(str(b.get('where') or ''),'בוטל בדף בקרה')); LWT.ended=None      # V0.10: where it was cancelled (V0.11 last checks: the click is the cancel itself: its own answer says it)
                r_['gov']=gov_of(k_); return self.send_(J(r_),jt)
            if self.path.startswith('/api/consent/ticket'):          # V0.03: step 1 of a critical action: the preview and a one-time ticket
                k_=str(b.get('kind') or '')
                if k_ not in CNSN.KINDS: return self.send_(J({'ok':False,'error':'פעולה לא מוכרת'}),jt)
                return self.send_(J(CNSN.ticket(k_,consent_preview(k_,b))),jt)
            if self.path.startswith('/api/installs/quarantine') or self.path.startswith('/api/installs/stop'):     # V0.08: another install on this computer
                L_=UPG.find_installs(HOME)
                try: src_=next(x for x in L_ if x['idx']==int(b.get('idx')))
                except Exception: return self.send_(J({'ok':False,'error':'ההתקנה לא נמצאה (רענן את הדף)'}),jt)
                if self.path.startswith('/api/installs/quarantine'):
                    if not consent_ok('quarantine_keys',b): return self.send_(J({'ok':False,'error':consent_err('quarantine_keys')}),jt)
                    r_=UPG.quarantine_keys(HOME,src_['folder']); log('keys quarantined',src_['name'],r_.get('moved')); TWX['t']=0.; TWX['res']=None
                    return self.send_(J(r_),jt)
                if not consent_ok('stop_other',b): return self.send_(J({'ok':False,'error':consent_err('stop_other')}),jt)
                r_=UPG.stop_running(src_['folder'],log,30); TWX['t']=0.; TWX['res']=None
                return self.send_(J(dict(ok=r_ is not False,stopped=r_,error=None if r_ is not False else 'הבוט ההוא לא עצר: סגור את החלון שלו',
                                         note=None if r_ is not None else 'הבוט ההוא לא ענה (אין לו port.txt, או שהוא כבר לא רץ), ולכן לא נשלחה אליו בקשה. אם החלון שלו עדיין פתוח, סגור אותו.')),jt)     # V0.10: None = not reached, not "stopped"
            if self.path.startswith('/api/tools/continue'):          # V0.03: continue an earlier folder now (its bot stops; this one restarts)
                L_=UPG.continue_candidates(HOME)
                # V0.10: with no folder named and more than one candidate the first one was taken (it could be the one running); now the page names it
                # V0.11: continuity.need_idx (default on = V0.10); off = V0.09: the first candidate is taken
                if b.get('idx') is None and len(L_)>1 and cfgv('continuity','need_idx',True): return self.send_(J({'ok':False,'error':'יש כמה תיקיות שאפשר להמשיך מהן: בחר אחת בטבלת ההתקנות ("המשך מכאן")'}),jt)
                try: src_=next(x for x in L_ if x['idx']==int(b.get('idx',L_[0]['idx'] if L_ else -1)))
                except Exception: return self.send_(J({'ok':False,'error':'לא נמצאה תיקייה קודמת להמשיך ממנה'}),jt)
                if UPG.staged_on(HOME) and not UPG.staged_continue_allowed(): return self.send_(J({'ok':False,'error':'ההמשכיות כבויה בהפעלה הזו (BOT_NO_CONTINUE=1), ולכן ההמשך לא היה מתבצע אחרי ההפעלה מחדש'}),jt)
                if not consent_ok('continue',b): return self.send_(J({'ok':False,'error':consent_err('continue')}),jt)
                r_s=UPG.stop_running(src_['folder'],log,60)
                if r_s is False: return self.send_(J({'ok':False,'error':'הבוט בתיקייה ההיא עדיין רץ. סגור את החלון שלו ונסה שוב.'}),jt)
                # V0.11 (S0-23, continuity.safe_move): whether that bot is stopped for sure goes with the staged continue, so the restart moves its
                # parts at once (a bot that did not answer and may still run is not moved: the restart waits for it)
                st_=UPG.stop_confirmed(src_['folder'],r_s,home=HOME) if cfgv('continuity','safe_move',True) else None
                # V0.08: a folder that already continued another one gives that one its state back first (back_first)
                r_=UPG.stage_continue(HOME,src_['folder'],back_first=os.path.exists(f'{HOME}/state/continued.json'),stopped=st_); log('continue staged from',src_['folder']); threading.Timer(2.,lambda: orderly_exit(5,'המשך מתיקייה קודמת')).start()
                return self.send_(J(dict(r_,restart=True)),jt)
            if self.path.startswith('/api/tools/move_back'):         # V0.03: undo the continue (the state goes back to the folder it came from)
                if not consent_ok('move_back',b): return self.send_(J({'ok':False,'error':consent_err('move_back')}),jt)
                p_=f'{HOME}/state/continued.json'
                if not os.path.exists(p_): return self.send_(J({'ok':False,'error':'התיקייה הזו לא המשיכה תיקייה קודמת'}),jt)
                open(f'{HOME}/state/move_back.flag','w').write('1'); threading.Timer(2.,lambda: orderly_exit(5,'החזרה לתיקייה הקודמת')).start()
                return self.send_(J(dict(ok=True,restart=True)),jt)
            if self.path.startswith('/api/tools/import_keys') or self.path.startswith('/api/tools/migrate'):
                L_=UPG.find_installs(HOME)
                try: src_=next(x for x in L_ if x['idx']==int(b.get('idx')))
                except Exception: return self.send_(J({'ok':False,'error':'בחר התקנה מהרשימה'}),jt)
                if self.path.startswith('/api/tools/import_keys'):
                    r_=UPG.import_keys(HOME,src_['folder'],overwrite=bool(b.get('overwrite')))
                    if 'ops.json' in (r_.get('copied') or []): SEC.ops_merge(HOME,conf)          # V0.11 S2D fix round: Telegram and the heartbeat of the earlier folder
                    if r_.get('ok'):
                        for bb_ in list(ACCTS.values()):
                            with bb_.lock: bb_.public=None; bb_._build_venue(); bb_._publish(bb_.last_quote)
                    log('keys imported from',src_['version'],r_.get('copied')); return self.send_(J(r_),jt)
                if not consent_ok('migrate',b): return self.send_(J({'ok':False,'error':consent_err('migrate')}),jt)
                if any(bb_.st.get('mode')=='live' for bb_ in ACCTS.values()): return self.send_(J({'ok':False,'error':'כבה קודם את המסחר האמיתי כאן'}),jt)
                r_=UPG.stage_migration(HOME,src_['folder']); log('migration staged from',src_['folder']); threading.Timer(2.,lambda: orderly_exit(5,'העברה')).start()
                return self.send_(J(dict(r_,restart=True)),jt)
            if self.path.startswith('/api/missed/run'):
                d_=str(b.get('day') or dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%d'))[:10]
                JOBS.thread('missed',missed_job,d_,wait=600,tries=1); return self.send_(J({'ok':True,'started':True,'day':d_}),jt)
            if self.path.startswith('/api/lab/approve'):
                if X7['lab'] is None: return self.send_(J({'ok':False,'error':'המעבדה לא עלתה'}),jt)
                r_=X7['lab'].approve(str(b.get('id') or ''),bool(b.get('yes')),b.get('note') or ''); log('lab approval',b.get('id'),b.get('yes'),r_.get('ok')); return self.send_(J(r_),jt)
            if self.path.startswith('/api/report/'):
                a_=self.path.split('/api/report/')[-1].split('?')[0]
                if RPT[0] is None: return self.send_(J({'ok':False,'error':'הדוח עוד לא עלה. נסה בעוד דקה.'}),jt)
                if a_=='test':
                    o_=scorecard_view(fresh=True); t_=RPT[0].make(o_,report_extra(SCC.get('snap') or {}),SCC.get('lab_rows'),test=True); ok_,er_=tg_now(t_); log('test report',len(t_),'chars','sent' if ok_ else er_)
                    return self.send_(J({'ok':True,'sent':ok_,'error':er_,'text':t_}),jt)
                if a_=='settings':
                    h_=b.get('hour')
                    if h_ is not None:
                        try: RPT[0].hour=int(h_)%24; RPT[0].st['hour']=RPT[0].hour
                        except Exception: return self.send_(J({'ok':False,'error':'שעה לא תקינה'}),jt)
                    if b.get('on') is not None: RPT[0].st['on']=bool(b.get('on'))
                    RPT[0].save(); SCC['t']=0; return self.send_(J({'ok':True,'hour':RPT[0].hour,'on':RPT[0].st.get('on',True)}),jt)
                return self.send_(J({'ok':False,'error':'פעולה לא מוכרת'}),jt)
            if self.path.startswith('/api/verify'):
                if VER['busy']: return self.send_(J({'ok':False,'error':'הבדיקה כבר רצה'}),jt)
                threading.Thread(target=verify_job,args=(bool(b.get('quick')),),daemon=True).start(); return self.send_(J({'ok':True,'started':True}),jt)
            if self.path.startswith('/api/accounts/'):
                a=self.path.split('/api/accounts/')[-1].split('?')[0]
                if a=='add':
                    r=ACM.add(b.get('name'),b.get('label'),b.get('kind') or 'spot')
                    if r.get('ok'): build_accounts(start=bool(X7.get('accounts_started'))); trail_account(r['account']['name'],'add')      # MB1A fix round (T4)
                elif a=='remove':
                    n_=str(b.get('name') or ''); bb=ACCTS.get(n_); mb=MARG.get(n_)
                    if not consent_ok('account_remove',b): r={'ok':False,'error':consent_err('account_remove')}
                    elif bb is not None and bb.st.get('mode')!='off': r={'ok':False,'error':'כבה קודם את המסחר בחשבון'}
                    elif mb is not None and mb.st.get('stage')=='live': r={'ok':False,'error':'צא קודם ממצב כסף אמיתי'}
                    else:
                        r=ACM.remove(n_)
                        if r.get('ok'):
                            for d_ in (ACCTS,MARG):
                                x_=d_.pop(n_,None)
                                if x_ is not None: x_.stop=True
                            if bb is not None: trail_account(n_,'remove')      # MB1A fix round (T4): its manifest part leaves the approved baseline
                            if ES('gov_own_acct',True):     # V0.10: its waiting request to turn the harvest to real money ends with it (V0.09: it stayed)
                                raises_end('החשבון הוסר',n_)          # V0.11 stage 2 (S2C): and its waiting starts of a sleeve and approvals of a route
                                cx_=gov_cancel('harvest_real:'+n_,'החשבון הוסר')
                                if cx_.get('cancelled'): r['note']=((r.get('note') or '')+' הבקשה הממתינה שלו להעביר את קציר הטווח לכסף אמיתי בוטלה.').strip()
                else: r={'ok':False,'error':'פעולה לא מוכרת'}
                log('accounts',a,b.get('name'),r.get('ok')); return self.send_(J(r),jt)
            if self.path.startswith('/api/loop/envelope'):
                e0_=dict(LOOP.st.get('envelope') or {}); r=LOOP.set_envelope(bool(b.get('on')),b.get('total_usd') or 0,b.get('per_family_usd') or 0,b.get('max_day_loss_usd') or 0,b.get('max_dd_pct') or 20,b.get('allowed') or [],b.get('confirm'))
                if r.get('ok'): envelope_word(e0_,r.get('envelope') or {})          # V0.11 last checks (S2E-E1)
                log('envelope','on' if b.get('on') else 'off','ok' if r.get('ok') else r.get('error')); return self.send_(J(r),jt)
            if self.path.startswith('/api/replay'):                    # 9.9.21: the user opens the vault of the time machine (once per version), or starts the arena replay again
                if b.get('action')=='open_vault':
                    if RPX['busy']: return self.send_(J(dict(ok=False,error='ההרצה רצה עכשיו; נסה שוב בעוד כמה דקות')),jt)
                    if (b.get('confirm') or '').strip()!='פתח כספת': return self.send_(J(dict(ok=False,error='הקלד בדיוק: פתח כספת')),jt)
                    RPX['busy']=True
                    try: h_,ex_,C_,F_,MP_=replay_inputs(); rc_=conf.get('replay') or {}; r_=replay().open_vault(h_,ex_,C_,F_,{k_:rc_[k_] for k_ in ('start','vault_days') if rc_.get(k_) is not None},MP_); replay().view()
                    finally: RPX['busy']=False
                    return self.send_(J(r_),jt)
                if b.get('action')=='restart_arena' and not RPX['busy']: replay().reset_arena(); return self.send_(J(dict(ok=True)),jt)
                return self.send_(J(dict(ok=False,error='פעולה לא מוכרת')),jt)
            if self.path.startswith('/api/exec_auto'):                 # 9.9.17: the user takes the automatic waiting time back, or looks for a margin key now
                if LVB and b.get('clear'): gov_cancel('exec_wait:main','החזרת את זמן ההמתנה להגדרה')          # V0.11 FINB (OWN-1): his later word: a longer wait he approved before does not come back a day later
                r=(LVB.clear_exec_auto('ביטלת מהדף') if b.get('clear') else LVB.find_margin_key() if b.get('margin') else {'ok':False}) if LVB else {'ok':False}; return self.send_(J(r),jt)
            if self.path.startswith('/api/one'):                       # 9.9.16: the user manages the one decision's real route
                r=one_set(b); log('one route set',b.get('mode'),b.get('max_stake'),b.get('cap_pts'),'approve' if b.get('approve') else ('revoke' if 'approve' in b else ''),r.get('ok')); return self.send_(J(r),jt)      # V0.11 (RISK-1): one_set
            if self.path.startswith('/api/loop/authority'):           # V0.02: the authority, on / off / release a freeze (one click; the page asks once)
                r=authority_set(str(b.get('action') or ''),b.get('kind'),b.get('confirm')); log('authority',b.get('action'),b.get('kind') or '','ok' if r.get('ok') else r.get('error')); return self.send_(J(r),jt)
            if self.path.startswith('/api/loop/autonomy'):            # 9.9.13: the highest rung of the autonomy ladder (2 = raises by itself, with its phrase)
                r=LOOP.set_autonomy(b.get('level'),b.get('confirm'))
                if r.get('ok') and str(b.get('level')) in ('0','1'): last_word(None,act='ladder_off')          # V0.11 last checks (S2E-E1)
                log('autonomy',b.get('level'),'ok' if r.get('ok') else r.get('error')); return self.send_(J(r),jt)
            if self.path.startswith('/api/loop/accept'):              # 9.9.3 (K3): a pending promotion, accepted with the phrase typed again
                r=LOOP.accept(str(b.get('id') or ''),b.get('confirm'),ACCTS); log('loop accept',b.get('id'),'ok' if r.get('ok') else r.get('error')); return self.send_(J(r),jt)
            if self.path.startswith('/api/loop/reject'):
                r=LOOP.reject(str(b.get('id') or ''))
                if r.get('ok'): last_word(None,act='loop_reject',only=lambda k_,p_: k_=='loop:'+str(b.get('id') or ''))          # V0.11 last checks (S2E-E1)
                return self.send_(J(r),jt)
            if self.path.startswith('/api/loop/run'):
                if CUR.get('pr') is None: return self.send_(J({'ok':False,'error':'הנתונים עוד נטענים'}),jt)
                JOBS.thread('loop',loop_job,CUR['pr'],CUR.get('r7'),float(S.get('price') or 0),wait=60,tries=0); return self.send_(J({'ok':True,'started':True}),jt)
            if self.path.startswith('/api/events/'):
                a=self.path.split('/api/events/')[-1].split('?')[0]
                r=UEV.add(b.get('t'),b.get('name')) if a=='add' else UEV.drop(b.get('id')) if a=='drop' else {'ok':False,'error':'פעולה לא מוכרת'}
                return self.send_(J(r),jt)
            if self.path.startswith('/api/audit/obmodel'):
                JOBS.thread('obmodel',OBM.run,HOME,harvest_fee()*100,wait=60,tries=0); return self.send_(J({'ok':True,'started':True}),jt)
            if self.path.startswith('/api/engine9/train'):
                if BHX.get('h') is None: return self.send_(J({'ok':False,'error':'הנתונים עוד נטענים'}),jt)
                if BHX.get('p9_busy'): return self.send_(J({'ok':False,'error':'אימון כבר רץ'}),jt)
                BHX['p9_busy']=True; JOBS.thread('path9_train',path9_train_job,wait=600,tries=1); return self.send_(J({'ok':True,'started':True}),jt)
            if self.path.startswith('/api/aibrain/'):
                a=self.path.split('/api/aibrain/')[-1].split('?')[0]
                if a=='cfg': r=AIB.set_cfg(**{k_:b.get(k_) for k_ in ('on','every_h','max_calls_day','model','price_in_per_m','price_out_per_m','mode','fallback','committee','tools','max_tool_rounds','local_url','local_model') if k_ in b})
                elif a=='tool':                                    # 9.2: "ask the bot": the same tools the brain has, run by the user
                    try: r=dict(ok=True,result=ai_tool(str(b.get('name')),b.get('input') if isinstance(b.get('input'),dict) else {}))
                    except Exception as e_: r=dict(ok=False,error=f'{type(e_).__name__}: {str(e_)[:160]}')
                elif a=='decide': r=ai_decide(force=True)
                elif a=='relay':
                    px_=float(S.get('price') or 0); r=AIB.relay_answer(b.get('text'),px_) if px_ else {'ok':False,'error':'אין מחיר עדיין'}
                    if r.get('ok'): P9.xp('ai_decision',source='relay',**{k_:r['decision'].get(k_) for k_ in ('id','px','exposure','expect','why')})
                elif a=='note': r=AIB.clear_notes() if b.get('clear') else AIB.add_note(b.get('text'))
                elif a=='adopt':
                    h_=next((x for x in ANA.st['hypotheses'] if x['id']==b.get('id')),None); ok_=bool(h_) and RT.validate(json.loads(h_['rule']) if h_ else None)[0] if h_ else False
                    r={'ok':bool(ok_ and book_add(h_,'אימצת בעצמך'))}; r.update({} if r['ok'] else {'error':'הכלל לא נמצא, לא תקין, או כבר בספר'})
                elif a=='drop_rule': AIB.st['book']=[x for x in AIB.st.get('book',[]) if x['id']!=b.get('id')]; AIB.save(); r={'ok':True}
                elif a=='authority':
                    # V0.10: the request's body decides nothing about the governance: until V0.09 a body flag '_gov' skipped the 24 hours here (no
                    # page sent it; a due change is applied by gov_tick's own call to AIB.set_authority, not through this route)
                    if bool(b.get('on')) and gov_delay_on():
                        # V0.10: what set_authority would refuse when it comes due (the loop has not made the brain a candidate) is refused now
                        r=gov_request('ai_authority','מוח AI מקבל סמכות על יעד הליבה',dict(on=True,confirm=b.get('confirm')),check=lambda: CNSN.ok('ai_authority',b.get('confirm')),err=consent_err('ai_authority'),
                                      pre=lambda: AIB.authority_block(((LOOP.st.get('verdicts') or {}).get('ai') or {}).get('verdict')))
                        r['gov']=gov_of('ai_authority')
                    else:
                        if not bool(b.get('on')): gov_cancel('ai_authority','כובה'); last_word('main',act='ai_off')          # V0.11 last checks (S2E-E1): and its route's approval, and the end of it that waited
                        r=AIB.set_authority(bool(b.get('on')),b.get('confirm'),((LOOP.st.get('verdicts') or {}).get('ai') or {}).get('verdict'))
                        if bool(b.get('on')) and (r or {}).get('ok'): route_click_approval('ai_authority','main')      # V0.11 stage 2 (S2C, M9)
                elif a=='rule':
                    ok_,err_,R_=RT.validate(b.get('rule'))
                    if not ok_: r={'ok':False,'error':err_}
                    else:
                        h_=ANA.add_hypothesis(R_.get('name') or 'כלל שלך',json.dumps(R_,ensure_ascii=False),str(b.get('why') or ''),'מבחן אוטומטי מ-2022 (ruletest)',source='אתה (כלל)')
                        if h_: JOBS.thread('ruletest',ruletest_job,h_['id'],R_,wait=600,tries=2,exclusive=False)
                        r={'ok':bool(h_),'hypothesis':h_} if h_ else {'ok':False,'error':'הכלל קיים כבר'}
                else: r={'ok':False,'error':'פעולה לא מוכרת'}
                log('ai brain control',a,'ok' if r.get('ok') else r.get('error')); return self.send_(J(r),jt)
            if self.path.startswith('/api/analyst/'):
                a=self.path.split('/api/analyst/')[-1].split('?')[0]
                if a=='key': r=ANA.save_key(b.get('key'))
                elif a=='cfg': r=ANA.set_cfg(b.get('on'),b.get('model'),b.get('max_calls_day'),b.get('hour'))
                elif a=='ask': r=ANA.ask(analyst_digest(),force=True)
                elif a=='hypothesis':
                    h_=ANA.add_hypothesis(str(b.get('name') or ''),str(b.get('rule') or ''),str(b.get('why') or ''),str(b.get('test') or ''),source='אתה')
                    r={'ok':bool(h_),'hypothesis':h_} if h_ else {'ok':False,'error':'כלל ריק או קיים כבר'}
                else: r={'ok':False,'error':'פעולה לא מוכרת'}
                log('analyst',a,'ok' if r.get('ok') else r.get('error')); return self.send_(J(r),jt)
            if self.path.startswith('/api/factory/'):
                a=self.path.split('/api/factory/')[-1].split('?')[0]
                if a=='idea':
                    try: pp={k_:float(v_) for k_,v_ in (b.get('params') or {}).items()}
                    except Exception: pp=None
                    r=fac().add(str(b.get('template') or ''),pp or {},'אתה',float(b.get('evidence') or 1.),by='user') if pp is not None else {'ok':False,'error':'פרמטרים לא תקינים'}
                elif a=='test':
                    iid=str(b.get('id') or '')
                    if iid not in fac().st['ideas']: r={'ok':False,'error':'אין רעיון כזה'}
                    else:
                        pr=CUR.get('pr')
                        if pr is None: r={'ok':False,'error':'הנתונים עוד נטענים'}
                        else:
                            dd2=pr['d'].close; dd2=dd2[(dd2.index+pd.Timedelta(days=1))<=pd.Timestamp.now(tz='UTC')].astype(float)
                            res_=fac().test_one(dd2,v7=v7_daily(dd2),force_id=iid); REG.register_auto(fac().registry_rows()); r={'ok':True,'result':res_}
                else: r={'ok':False,'error':'פעולה לא מוכרת'}
                log('factory control',a,'ok' if r.get('ok') else r.get('error')); return self.send_(J(r),jt)
            if self.path.startswith('/api/margin/'):
                mb=MARG.get(str(b.get('acct') or _q(self.path,'acct') or ''))
                if mb is None: return self.send_(J({'ok':False,'error':'אין חשבון מרג\'ין כזה'}),jt)
                a=self.path.split('/api/margin/')[-1].split('?')[0]
                if a=='stage': r=dict(ok=False,error="שלב הכסף האמיתי של המרג'ין מוקפא ב-V0.06 (freeze.margin_live): "+FREEZE['margin_live'][1]) if (b.get('stage')=='live' and FRZ('margin_live')) else mb.set_stage(b.get('stage'),b.get('confirm'))
                elif a=='pre_approve': r=mb.pre_approve(b.get('confirm'))            # 9.9.19: consent, once, to go to real money by itself when ready
                elif a=='keys': r=mb.save_keys(b.get('key'),b.get('secret'))
                elif a=='config':
                    r=mb.set_actions(b.get('open'),b.get('close'),b.get('params'),b.get('leverage'),b.get('allow_2x'),b.get('confirm2'),b.get('deposit_usd'))
                    if r.get('ok'): ACM.save_settings(mb.name,dict(actions=mb.cfg['actions'],action_params=mb.cfg['action_params'],leverage=mb.cfg['leverage'],allow_2x=mb.cfg['allow_2x'],deposit_usd=mb.cfg.get('deposit_usd')))
                elif a=='test_position': r=mb.test_position(b.get('confirm'))
                elif a=='discover': r=mb.discover(b.get('confirm'))
                elif a=='resume': r=mb.resume()
                elif a=='read': mb.read(); mb._publish(); r={'ok':True,'positions':mb.st.get('positions')}
                else: r={'ok':False,'error':'פעולה לא מוכרת'}
                log('margin control',mb.name,a,'ok' if (r or {}).get('ok',True) else (r or {}).get('error')); return self.send_(J(r),jt)
            if self.path.split('?')[0]=='/api/live/halt_all':
                # 9.9.2: one stop for every real-money executor (spot accounts and margin), with the cancels sent and then confirmed by each
                out_=halt_all('עצירה כללית מהדף')
                log('halt all',out_); alert('halt','⛔ עצירה כללית: '+', '.join(f'{k_} {v_}' for k_,v_ in out_.items()),counted=True); return self.send_(J({'ok':True,'accounts':out_}),jt)
            LVB_=bot_of(self.path,b)
            if LVB_ is None: return self.send_(J({'ok':False,'error':'המבצע לא עלה' if LVB is None else 'אין חשבון כזה'}),jt)
            bot=LVB_
            a=self.path.split('/api/live/')[-1].split('?')[0]; rules0_=list((getattr(bot,'cfg',None) or {}).get('lab_rules') or [])
            if a=='mode' and b.get('mode')=='live':
                try: sec_live_on(bot)            # V0.11 S2D (X7 S1): a record
                except Exception: log('security record',traceback.format_exc()[-300:])
            if a=='mode':
                r=bot.set_mode(b.get('mode'),b.get('confirm'),b.get('usd'),keep_history=bool(b.get('keep_history')))
                if (r or {}).get('ok') and b.get('mode') in ('off','shadow'): last_word(bot.name,act='account_off')          # V0.11 last checks (S2E-E1): the one table (WORDS): what waited to raise anything in this account ends
            elif a=='core_mode':
                m_=b.get('mode')
                if m_ in bot.CORE_MODES and (m_!='experiment' or (bot.st.get('experiment') or {}).get('state')=='on'): last_word(bot.name,act='core_mode',only=lambda k_,p_: mode_of(k_)!=m_)          # V0.11 last checks (S2E-E1): every request that would set another mode
                r=bot.set_core_mode(m_)
            elif a=='experiment':
                r=bot.set_experiment(b.get('id'),b.get('budget_usd'),b.get('loss_cap_pct'),b.get('confirm'),eligible=[i_['id'] for i_ in fac().eligible()])
                if r.get('ok'): fac().set_experiment(str(b.get('id')),b.get('budget_usd'),b.get('loss_cap_pct'),b.get('confirm'))      # the idea moves to 'experiment' in the factory too
            elif a=='experiment_stop':
                ex_=(bot.st.get('experiment') or {}); r=bot.stop_experiment('עצרת מהדף')
                if r.get('ok') and ex_.get('id'): fac().stop_experiment(ex_['id'],'עצרת מהדף')
                if r.get('ok') and ES('route_last_word',True): last_word(bot.name,'הניסוי נעצר',route='experiment')          # V0.11 S2C second fix round: his last word on it
            elif a=='risk':
                w0_=risk_now(bot); g_=risk_gov(bot,{k_:b.get(k_) for k_ in ('risk_dial','max_equity_usd','max_order_usd','lab_trial_share','reprice_minutes','use_post_only','use_exchange_stop','event_guard','lab_rules','exec_split')})
                r=bot.set_risk(confirm=b.get('confirm'),**g_['now'])      # MB1A fix round (enforce.switch_gov): a widened cap that waits is not in 'now'
                if r.get('ok'): ACM.save_settings(bot.name,r['cfg']); risk_word(bot,w0_); r=risk_gov_after(bot,g_,r)
            elif a=='keys': r=bot.save_keys(b.get('key'),b.get('secret'),b.get('account_id'),b.get('legacy_uid'),b.get('legacy_key'),b.get('legacy_secret'),b.get('margin_key'),b.get('margin_secret'))
            elif a=='limit_only': r=bot.set_limit_only(bool(b.get('on')))
            elif a=='halt': bot.halt('manual','עצירה ידנית מהדף'); r={'ok':True}; last_word(bot.name,act='halt')          # V0.11 last checks (S2E-E1): as the stop of everything
            elif a=='resume': r=bot.resume(b.get('kind'),b.get('confirm'))
            elif a=='states_ticket': r=bot.states_ticket() if consent_ok('states_ticket',b) else dict(ok=False,error=consent_err('states_ticket'))     # V0.11 S2A second fix round: the trading states' record only; no halt or block is lifted
            elif a=='dismiss_warning': r=bot.dismiss_warning(b.get('kind'),b.get('hours') or 24)       # 9.9.15: a warning is dismissed, a stop is overridden, the mode is chosen
            elif a=='override':
                r=bot.override(str(b.get('key') or ''),b.get('hours') or 24,off=bool(b.get('off'))); override_note(bot.name,'override',dict(key=b.get('key'),hours=b.get('hours'),off=bool(b.get('off'))),r)
            elif a=='halt_mode':
                r=bot.set_halt_mode(str(b.get('mode') or '')); override_note(bot.name,'halt_mode',dict(mode=b.get('mode')),r)
            elif a=='swing':
                if not b.get('on'): last_word(bot.name,act='swing_off')          # V0.11 last checks (S2E-E1)
                r=bot.set_swing(bool(b.get('on')),b.get('confirm'))
            elif a=='test': r=bot.test_connection(trade=bool(b.get('trade',True)))
            elif a=='test_margin': r=bot.test_margin()
            elif a=='test_margin_api': r=bot.test_margin_api()
            elif a=='test_order_types': r=bot.test_order_types()
            elif a=='loss_stop': r=loss_stop_route(bot,b)      # V0.11 F4 (FB-16): 'on' only with the click's approval; leaving it (fix round): the click, a reason, the governance wait
            elif a=='loss_stop_reset': r=loss_stop_route(bot,b,reset=True)
            elif a=='verify_execution': r=bot.verify_execution() if consent_ok('verify_exec',b) else dict(ok=False,error=consent_err('verify_exec'))     # V0.06: two deliberate minimum orders
            elif a=='perf_restart':      # V0.08: a new starting point for the profit (nothing is sent); the loop's real index is anchored again, so its ledger has no jump
                r=bot.perf_restart(b.get('confirm')) if consent_ok('perf_restart',b) else dict(ok=False,error=consent_err('perf_restart'))
                if r.get('ok'): (LOOP.st.get('real_twr_anchor') or {}).pop(bot.name,None)
            elif a=='rebase': r=bot.rebase()
            elif a=='liquidate':
                # V0.10: the sale turns the harvest off; a request waiting to turn it to real money ends with it, inside the sale (until V0.09 it
                # applied later under the halt, and the sale's money went back to the harvest). engine_safety.gov_stop_ends; off = V0.09. The
                # cancel gives the dollars set aside back in this account only, under the lock the sale already holds (gov_cancel), so two sales
                # at the same moment on two accounts do not wait for each other's lock
                cx_={}; bf_=(lambda: cx_.update(gov_cancel('harvest_real:'+bot.name,'מכירת חירום'))) if ES('gov_stop_ends',True) else None
                if bf_ is not None:
                    def bf_(bf1_=bf_): raises_end('מכירת חירום',bot.name); bf1_()          # V0.11 stage 2 (S2C): and its waiting starts of a sleeve and approvals of a route
                if bf_ is not None and bot.name=='main' and ES('one_down_only',True):
                    # V0.11 (RISK-1 fix round): the sale of the main account (the one decision's real route moves its core) also ends a waiting
                    # request for steps above V7; a cancel that fails does not stop the sale (_one_cancel), and the request is not applied while stopped
                    def bf_(bf0_=bf_):
                        cx_['one_cancelled']=bool(_one_cancel('מכירת חירום').get('cancelled')); bf0_()
                r=bot.liquidate(b.get('confirm'),before=bf_)
                if cx_.get('cancelled'): r['note']=((r.get('note') or '')+' הבקשה הממתינה להעביר את קציר הטווח לכסף אמיתי בוטלה.').strip()
            elif a=='order': r=bot.manual_order(b.get('side'),b.get('kind'),b.get('usd'),b.get('btc'),b.get('price'))
            elif a=='cancel': r=bot.cancel_order(str(b.get('cid') or ''))
            elif a=='add_flow': r=bot.add_flow(b.get('usd'),b.get('when'),str(b.get('note') or ''))
            elif a=='remove_flow': r=bot.remove_flow(str(b.get('id') or ''))
            elif a=='cancel_foreign': r=bot.cancel_foreign(str(b.get('key') or ''),confirm=consent_ok('cancel_foreign',b))
            elif a=='harvest':
                # V0.10: the request's body decides nothing about the governance or the approval: until V0.09 a body flag '_gov' skipped the
                # 24 hours AND passed the click approval (confirm=CLICK) for real money. No page sent it; a due request is applied by
                # gov_tick's own call to bot.set_harvest, not through this route
                ask_=bool(b.get('mode')=='real' and gov_delay_on() and (bot.st.get('harvest') or {}).get('mode')!='real'); b=harvest_merge(bot,b) if ask_ else b          # V0.11 last checks (S2E-E1)
                if b.get('mode')=='real' and gov_delay_on() and ((bot.st.get('harvest') or {}).get('mode')!='real'):
                    # V0.10: the request names its account when it is not the main one (the governance table and Telegram showed only "the harvest")
                    r=gov_request('harvest_real:'+bot.name,'קציר טווח בכסף אמיתי'+('' if bot.name=='main' else f' (חשבון {bot.label})'),dict(acct=bot.name,mode='real',budget=b.get('budget'),confirm=True,max_loss_pct=b.get('max_loss_pct'),depth=b.get('depth')),
                                  check=lambda: CNSN.ok('harvest_real',b.get('confirm')),err=consent_err('harvest_real'),
                                  over=harvest_over(bot,b),pre=lambda: bot.hv_real_check(budget=b.get('budget')) or bot.hv_value_check(max_loss_pct=b.get('max_loss_pct'),depth=b.get('depth')))       # V0.10: what set_harvest would refuse when it comes due, refused now (V0.11: also a max loss or depth that is not a number, live.safety.hv_bad_value)
                    harvest_word(bot,b,ask=r); rv_=bot.hv_reserve() if r.get('pending') else 0.
                    if rv_:      # V0.10: the budget is set aside while it waits (_hv_reserve_sync), and the page says so
                        r['reserve']=round(rv_,2); r['note']=(r.get('note') or '')+f' עד אז {rv_:.2f}$ שמורים לקציר: הליבה לא קונה בהם, ואם צריך היא מוכרת ביטקוין כדי לפנות אותם. ביטול מחזיר אותם לליבה.'
                    # V0.10: said now: it is not applied while the trading is stopped (gov_tick). V0.11: only while that is so (engine_safety.gov_stop_ends);
                    # with it off a due request IS applied under the halt and the warning was false (engine_safety.gov_halt_warn_follows; off = V0.10)
                    if r.get('pending') and bot._hard() and (ES('gov_stop_ends',True) or not ES('gov_halt_warn_follows',True)):
                        r['warning']='שים לב: המסחר בחשבון עצור עכשיו. אם הוא עדיין יהיה עצור כשהבקשה תגיע, היא לא תופעל; "המשך" מחדש את המסחר.'
                        r['note']=(r.get('note') or '')+' '+r['warning']
                    r['gov']=gov_of('harvest_real:'+bot.name)
                    if r.get('ok'): r['harvest']=bot.hv_view(bot.last_quote)       # the page draws the panel from the answer (with the dollars set aside)
                else:
                    cx_=dict(cancelled=False)
                    if b.get('mode') and b.get('mode')!='real': cx_=gov_cancel('harvest_real:'+bot.name,'הקציר הועבר ל-'+str(b.get('mode')))
                    n0_=harvest_now(bot); harvest_word(bot,b)          # V0.11 last checks (S2E-E1): off, paper or paused is his last word on every raise that waits; a smaller number, once it was taken
                    # V0.11 stage 2 (S2E): with the 24 hours turned off, the click brings back a harvest he had moved to shadow
                    kw_=dict(mode=b.get('mode'),budget=b.get('budget'),confirm=b.get('confirm'),max_loss_pct=b.get('max_loss_pct'),shadow_budget=b.get('shadow_budget'),depth=b.get('depth')); r=bot.hv_owner_real(**kw_) if b.get('mode')=='real' and hasattr(bot,'hv_owner_real') else bot.set_harvest(**kw_)
                    if (r or {}).get('ok'): harvest_word(bot,b,now_=n0_)
                    if cx_.get('cancelled'): r['note']='הבקשה הממתינה להעביר את הקציר לכסף אמיתי בוטלה, כי בחרת מצב אחר.'      # V0.10: said, not silent
                    r['gov']=gov_of('harvest_real:'+bot.name)
            elif a=='harvest_sell_all':
                r=bot.hv_sell_all(b.get('confirm'))          # (the sale first: it uses the click's one ticket)
                if (r or {}).get('ok'): last_word(bot.name,act='harvest_sell_all')          # V0.11 last checks (S2E-E1)
            elif a=='holds':
                with bot.lock: bot._holds_check(bot.last_bal,force=True); bot._publish(bot.last_quote)
                r={'ok':True,'holds':bot.st.get('holds')}
            else: r={'ok':False,'error':'פעולה לא מוכרת'}
            try: r=route_note(r,route_clicked(bot,a,b,r,rules0_))          # V0.11 stage 2 (S2C, M9): the click's approval record, or its 24 hours (fix round)
            except Exception: log('route approval',traceback.format_exc()[-200:])
            log('live control',bot.name,a,'ok' if (r or {}).get('ok',True) else (r or {}).get('error'))
            return self.send_(J(r),jt)
        except (BrokenPipeError,ConnectionAbortedError,ConnectionResetError): pass     # 9.9.4: as in do_GET
        except Exception as e:
            log('http post',traceback.format_exc()[-400:])
            try: self.send_(J({'ok':False,'error':type(e).__name__}),jt)
            except Exception: pass
KA=[None]
import socket, http.client, webbrowser
class Srv(ThreadingHTTPServer):
    # Windows: SO_REUSEADDR would let a second program share the port silently, so it is off there (a busy port then fails to bind and is detected)
    allow_reuse_address=(os.name!='nt')
    # V0.11 F3 (FB-11, engine_safety.http_backlog): the queue of connections not yet accepted. socketserver's 5 refused (Windows: reset) the
    # pages' requests when a busy moment delayed the accept loop; the browser retried them seconds later. 0 = stage 0 (5).
    request_queue_size=int(ES('http_backlog',64) or 5)
    daemon_threads=True
    def process_request(self,request,client_address):
        if ES('slo_v2',True): ACC_T[id(request)]=time.time()      # V0.11 F3 fix round (FB-11): when the connection was accepted (the /api/bar record)
        return super().process_request(request,client_address)
# V0.11 F3 fix round (FB-11, engine_safety.slo_v2): the field saw /api/bar take 6-13 s under load. The view cache keeps the heavy views out of
# the requests (and of the browser's 6 connections), but a thread that holds the interpreter lock in one long call (a numba function compiled
# without nogil, a long pandas or json call) holds every other thread of the process, /api/bar too, for that long. This cannot be measured
# here on the owner's PC, so the bot records it: the seconds from accepting each /api/bar connection to its answer (p50, p95, the slowest,
# and what ran then: the research jobs, the views being computed, whether a money step ran), on the control page (sysinfo: bar_latency),
# and a log line for an answer slower than 2 s (at most one in 10 minutes).
ACC_T={}
LAGM=HLT.LagMonitor(log=lambda *a: log(*a),ctx_fn=lambda: dict(views=sorted(k_ for k_,v_ in (VC.view().get('views') or {}).items() if v_.get('computing'))))
BARL={'lat':collections.deque(maxlen=500),'max':None,'slow':0,'logged':0.}
def bar_latency_note(t_acc):
    try:
        d_=round(time.time()-float(t_acc),3); BARL['lat'].append(d_)
        if BARL['max'] is None or d_>=BARL['max']['s'] or time.time()-BARL['max']['t']>86400:
            g_=HLT.gate_view(); BARL['max']=dict(s=d_,t=round(time.time()),at=time.strftime('%Y-%m-%d %H:%M:%S',time.gmtime()),research=g_.get('running'),money=bool(g_.get('busy')),
                                               views=sorted(k_ for k_,v_ in (VC.view().get('views') or {}).items() if v_.get('computing')))
        if d_>2.:
            BARL['slow']+=1
            if time.time()-BARL['logged']>600: BARL['logged']=time.time(); log('slow /api/bar',d_,'s; research',HLT.gate_view().get('running'),'views computing',(BARL['max'] or {}).get('views'))
    except Exception: pass
def bar_latency_view():
    L_=sorted(BARL['lat'])
    if not L_: return None
    q_=lambda p_: L_[min(len(L_)-1,int(p_*(len(L_)-1)+.5))]
    return dict(n=len(L_),p50_s=q_(.5),p95_s=q_(.95),max_s=L_[-1],slow_2s=BARL['slow'],slowest=BARL['max'])
def who_answers(port,host='127.0.0.1'):
    """None if nothing listens on the port, 'bot' if this bot answers there, otherwise a short description of the other program."""
    try: socket.create_connection((host,port),timeout=2).close()
    except OSError: return None
    try:
        c=http.client.HTTPConnection(host,port,timeout=4); c.request('GET','/api/ping'); r=c.getresponse(); b=r.read(100000); c.close()
        if r.status==200 and b'BTC_Bot_Live' in b:
            try: d_=json.loads(b.decode('utf-8','replace'))
            except Exception: d_={}
            if d_.get('home_id')!=HLT.home_id(HOME):        # 8.0: a bot from another folder, or an older version (no id), is not this bot
                return f"בוט אחר: גרסה {str(d_.get('version') or '?').replace('BTC_Bot_Live_v','').replace('.zip','')} מתיקייה {d_.get('folder') or '?'}"
            return 'bot'
        c=http.client.HTTPConnection(host,port,timeout=4); c.request('GET','/'); r=c.getresponse(); b=r.read(500000); sv=r.getheader('Server') or ''; c.close()
        if r.status==200 and 'בוט ביטקוין'.encode() in b: return 'bot'
        return f'another program (HTTP {r.status}' + (f', {sv}' if sv else '') + ')'
    except Exception as e: return f'another program ({type(e).__name__})'
def port_owner(port):
    """Windows: which program listens on the port (netstat + tasklist). PID 4 is the Windows HTTP service (HTTP.sys)."""
    if os.name!='nt': return None
    try:
        kw=dict(capture_output=True,text=True,errors='replace',timeout=20,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        pids=[]
        for ln in subprocess.run(['netstat','-ano'],**kw).stdout.splitlines():
            p=ln.split()
            if len(p)>=5 and p[0].upper().startswith('TCP') and p[1].rsplit(':',1)[-1]==str(port) and p[2].rsplit(':',1)[-1]=='0': pids.append(p[-1])
        out=[]
        for pid in dict.fromkeys(pids):
            if pid=='4': out.append('System, PID 4 (Windows HTTP service; see: netsh http show servicestate)'); continue
            t=subprocess.run(['tasklist','/FI',f'PID eq {pid}','/FO','CSV','/NH'],**kw).stdout.strip()
            out.append(f"{t.split(',')[0].strip(chr(34)) if t.startswith(chr(34)) else '?'}, PID {pid}")
        return '; '.join(out) or None
    except Exception: return None
def choose_port():
    """The configured port if free, then the port used last time, then 8766-8799. Returns (server, port, notes); server None = this bot already runs on port."""
    saved=None
    try: saved=int(open(f'{HOME}/state/port.txt').read().strip())
    except Exception: pass
    notes=[]
    for p in dict.fromkeys([PORT]+([saved] if saved else [])+list(range(8766,8800))):
        w=who_answers(p)
        if w=='bot': return None,p,notes
        if w: notes.append(dict(port=p,by=w,owner=port_owner(p))); continue
        w6=who_answers(p,'::1')
        if w6 and w6!='bot': notes.append(dict(port=p,by=w6+' on ::1',owner=port_owner(p))); continue
        for k in range(3):
            try: return Srv(('127.0.0.1',p),H),p,notes
            except OSError as e:
                err=f'{type(e).__name__} {getattr(e,"winerror",None) or e.errno}'
                if who_answers(p): break
                time.sleep(5)
        notes.append(dict(port=p,by=f'cannot open the port ({err})',owner=port_owner(p)))
    return False,None,notes
GUARD_PORT=58765; GUARD=[None]
def one_instance():
    """9.9.10: one bot per computer, whatever folder it runs from. A second copy (an old folder still running, the autostart next to a
    manual start) doubled the memory on a 4 GB PC and traded the same account; when the first copy was too busy to answer on its port, the
    second took the next port and ran beside it. The guard is a local socket the first copy holds for its whole life. Off:
    engine_safety.one_instance false. Not used under the tests' mock servers. V0.11 (S0-22, engine_safety.startup_lock): taken at the
    start of the file already (instlock.guard), before anything read state; this keeps that socket."""
    if ILK.GUARD[0] is not None: GUARD[0]=ILK.GUARD[0]; return True
    if not ES('one_instance') or os.environ.get('BOT_TEST_BASE') or os.environ.get('BOT_MULTI')=='1': return True
    import socket
    try:
        g=socket.socket(socket.AF_INET,socket.SOCK_STREAM)
        if os.name=='nt': g.setsockopt(socket.SOL_SOCKET,getattr(socket,'SO_EXCLUSIVEADDRUSE',-5),1)
        g.bind(('127.0.0.1',GUARD_PORT)); g.listen(1); GUARD[0]=g; return True
    except OSError: return False
if __name__=='__main__':
    if not one_instance():
        print('Another copy of the bot is already running on this computer (maybe from an older folder). Close it first: Task Manager, python.exe. Two copies share one account and one memory.')
        sys.exit(3)
    srv,PORT_,PN=choose_port()
    for n_ in PN: print(f"port {n_['port']} is used by {n_['by']}" + (f": {n_['owner']}" if n_.get('owner') else ''))
    if srv is None:
        print(f'The bot is already running: http://127.0.0.1:{PORT_}')
        if os.environ.get('BOT_OPEN')=='1': webbrowser.open(f'http://127.0.0.1:{PORT_}/')
        sys.exit(3)
    if srv is False:
        print('No free port between 8765 and 8799. Close the program that uses it, or set another "port" in config.json.'); sys.exit(4)
    PORT=PORT_; os.makedirs(f'{HOME}/state',exist_ok=True); open(f'{HOME}/state/port.txt','w').write(str(PORT)); write_token()
    try: open(f'{HOME}/OPEN_BOT.url','w').write(f'[InternetShortcut]\nURL=http://127.0.0.1:{PORT}/\n')
    except Exception: pass
    set_(port=PORT,port_notes=PN,migr995=MIGR995)
    try: trail_boot()                    # V0.11 stage 1 (MB1A, T4/T3): the manifest's baseline or its check, and the renewal list (records only)
    except Exception: log('trail',traceback.format_exc()[-300:])
    if MIGR995 and MIGR995.get('error'): tg(f"⚠️ גרסה 9.9.5: לא ניתן היה לכתוב את config.json ({MIGR995['error'][:80]}). נתוני ה-on-chain החיים נשארים כפי שהיו בקובץ; ההעברה תנוסה שוב בהפעלה הבאה.")
    if MIGR995 and MIGR995.get('first_on'):          # 9.9.5: say once what the migration changed
        tg('ℹ️ גרסה 9.9.5: הליבה עוברת לנתוני on-chain חיים' + (' (data.onchain_live הופעל ב-config.json, פעם אחת)' if MIGR995.get('changed') else '') + '. מבחן ההתאמה ירוץ על הקובץ שהמחשב אסף, '
           'ורק אם יעבור (99% מהימים ומעלה) הליבה תשתמש בנתונים. היעד של הליבה צפוי לעלות מ-25% לכ-50% (לפי המדידה על הנתונים שלך). '
           'להחזיר את המצב הקודם: "onchain_live": false בקטע data של config.json.')
    if PN: log('port', '; '.join(f"{n_['port']}: {n_['by']} {n_.get('owner') or ''}" for n_ in PN), f'-> using {PORT}')
    print(f'Report page: http://127.0.0.1:{PORT}  (OPEN_BOT.url in the bot folder opens it)')
    if os.environ.get('BOT_OPEN')=='1': threading.Timer(2.,lambda: webbrowser.open(f'http://127.0.0.1:{PORT}/')).start()
    KA[0]=OPS.keep_awake()
    mark_run_start()                     # V0.11 stage 1 (FB-10): before the pulse writes this run's first beat
    for n_,f_ in (('pulse',pulse_loop),('heartbeat',heartbeat_loop),('px_feed',px_feed_loop),('snapshots',snap_loop),('missed',missed_loop),('x28',x28_sched)): SUP.keep(n_,f_)
    SUP.keep('telegram',tg_loop)
    if ES('alert_outbox',True): SUP.keep('outbox',outbox_loop)          # V0.11 F4 (FB-15): the critical-event outbox
    SUP.keep('phone',phone_loop)          # V0.11 stage 2 (S2A, M3): /status and /kill from the phone (enforce.phone)
    if TL.BACKUP_CFG.get('sure',True): SUP.keep('backup',backup_loop)   # V0.11 F4 (FB-17): the first backup 2 minutes after the start, then daily
    RPT[0]=SCX.Reporter(HOME,conf.get("telegram_report_hour",6)); RPT[0].hour=int(RPT[0].st.get("hour",RPT[0].hour)); ALR[0]=SCX.Alerts(HOME); SUP.keep('report',report_loop); SUP.keep('selfcheck',selfcheck_loop)
    threading.Thread(target=srv.serve_forever,daemon=True).start(); log(f'report page: http://127.0.0.1:{PORT}')
    if ES('slo_v2',True): LAGM.start()                  # V0.11 F3 fix round (FB-11): how late a thread of the process wakes (the interpreter lock held)
    def guard():
        try: mainloop()
        except SystemExit as e: set_(phase='עצר',error=str(e)); log(str(e))
        except Exception as e:
            set_(phase='עצר',error=f'{type(e).__name__}: {e}'[:200]); log(traceback.format_exc()[-800:])
            # START_WINDOWS.cmd restarts the engine; the page keeps showing the error for two minutes first
            time.sleep(120); log('restarting after an error'); os._exit(1)
    threading.Thread(target=guard,daemon=True).start()
    try:
        while True: time.sleep(1)
    except KeyboardInterrupt:
        try: orderly_exit(None,'Ctrl+C')
        except Exception: pass
        try:
            if REC[0] is not None: REC[0].flush(close_open=True)
        except Exception: pass
        log('stopped')
