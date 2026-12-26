"""9.9.24: the gap between what the market offered and what the bot did, and what every gate is worth.

Until now a block was a Hebrew sentence in the event list: it could be read, but it could not be counted, priced or learned from. Here:
  GATES      the one registry of gate codes: every reason the executor (livebot.py) gives for not sending an order, or for sending a
             smaller one, has a code, a layer (data, risk, rule, exchange, budget, user, model, lesson), the override key that lifts
             it, and whether a lesson the user promoted may lift it (only a few rule gates may);
  blocks     the executor writes one line per block to <account folder>/blocks/YYYY-MM.jsonl (livebot._block); read here;
  what-if    for every block: what the blocked entry would have earned, from the minutes AFTER the block only (the entry is the open
             of the first minute after it), with the measured exit of that sleeve's frame (measure.py: the realizable percent if one
             is alive, else the close at the end of the frame), net of the measured cost (costs.py) at the order's size;
  ledger     per gate code: how many blocks, the dollars of opportunities it missed, the dollars of losses it saved, its net worth
             and a t statistic on blocks that do not overlap. A gate that costs money shows here, and so does one that earns its keep;
  gap        every rise of the market whose net after cost is positive (the zigzag at a reversal of one round-trip cost) and where
             it was lost, in order: no_signal -> signal_blocked (with the codes) -> sized_down -> placed_unfilled -> exit_early /
             exit_late -> captured.
For the time before the codes existed the reasons of the daily missed report (missed.gate_reasons) are mapped to the same codes.
Everything here is a report: it reads files, decides nothing and sends nothing. The lessons loop (lessons.py) reads its output."""
import os, json, csv, time, math, datetime as dt
import numpy as np
import tf28 as TF, costs as CO, measure as ME, stamp as SP

L_HE = dict(data='נתונים', risk='סיכון', rule='כלל', exchange='בורסה', budget='תקציב', user='משתמש', model='מודל', lesson='לקח')


def _g(he, layer, override=None, relax=False, kind='block'): return dict(he=he, layer=layer, override=override, relax=relax, kind=kind)


GATES = dict(
    # the account
    acct_off=_g('המסחר בחשבון כבוי', 'user'), acct_no_keys=_g('אין מפתחות לחשבון', 'user'),
    # stops
    halt_manual=_g('עצירה ידנית', 'user'), halt_balance=_g('עצירה: היתרה לא תואמת לספרים', 'risk'), halt_unknown=_g('עצירה: פקודות שהבוט לא שלח', 'risk'),
    halt_twin=_g('עצירה: עותק נוסף של הבוט', 'risk'), halt_expect=_g('רצפת הציפייה: אין כניסות חדשות', 'risk'), halt_other=_g('עצירה', 'risk'),
    # pauses
    pause_api=_g('השהיה: הבורסה לא עונה', 'exchange', 'pause_api'), pause_feed=_g('השהיה: אין מחיר חי', 'data', 'pause_feed'), pause_plan=_g('השהיה: התוכנית מהמנוע ישנה', 'data', 'pause_plan'),
    pause_dq=_g('השהיה: איכות הנתונים', 'data', 'pause_dq'), pause_price=_g('השהיה: מחיר CEX.IO רחוק מ-Bitstamp', 'data', 'pause_price'), pause_daycap=_g('תקרת הפקודות היומית', 'budget', 'pause_daycap'),
    dq_entry=_g('שעון המחשב לא מדויק: אין כניסות חדשות', 'data', 'dq_entry'), sync_unconfirmed=_g('מצב הפקודות בבורסה לא אושר', 'exchange', 'sync'),
    # the risk authority, the allocator, the market state
    risk_block=_g('רשות הסיכון חוסמת כניסות', 'risk', 'risk'), risk_size=_g('רשות הסיכון: גודל מוקטן', 'risk', kind='cut'), risk_max_buy=_g('רשות הסיכון: תקרת קנייה', 'risk', kind='cut'),
    cap_unknown=_g('תקרת החשיפה מוגדרת, והסכום שלה לכסף הזה עוד לא ידוע', 'risk'), cap_room=_g('אין מקום לקנייה מתחת לתקרת החשיפה', 'risk'),          # V0.11 S2B third fix round
    alloc_cap=_g('המקצה: תקרת המסלול', 'risk', kind='cut'), state_cash=_g('מצב השוק: נתח מהמזומן הפנוי', 'model', kind='cut'), size_cut=_g('הקטנת גודל (כמה סיבות יחד)', 'risk', kind='cut'),
    # the exchange and the budget
    exch_min=_g('מתחת למינימום של הבורסה', 'exchange'), exch_reject=_g('הבורסה דחתה את הפקודה', 'exchange'), api_budget=_g('תקציב הקריאות לבורסה נגמר לדקה', 'budget'), no_cash=_g('אין מספיק דולרים פנויים', 'budget'),
    # the core
    core_target_zero=_g('יעד הליבה של V7 הוא 0%', 'model'), core_gap_small=_g('ליבה: פער קטן מחצי המינימום', 'exchange'), core_min_flip=_g('ליבה: לא מעגלים לפקודה שמבטלת את הקודמת', 'rule'),
    # the range buy
    bid_no_level=_g('קניית טווח: אין רמה או סכום', 'model'), bid_expired=_g('קניית טווח: החלון נגמר', 'rule'), rule_a1_core0=_g('כלל A1: אין קניית טווח כשיעד הליבה 0%', 'rule', relax=True),
    rule_a2_cap=_g('כלל A2: תקרת נתח לקניית הטווח', 'rule', relax=True, kind='cut'), rule_d1_surprise=_g('כלל D1: הקטנה אחרי הפתעה כלפי מטה', 'rule', relax=True, kind='cut'),
    event_window=_g('חלון אירוע מאקרו: קנייה ממתינה', 'rule', relax=True),
    # the swing
    swing_below_theta=_g('תנודה קצרה: הסיכוי מתחת לסף', 'model'), swing_stale=_g('תנודה קצרה: האות ישן', 'data'), swing_cash_reserved=_g('תנודה קצרה: המזומן שמור לקניית הטווח', 'budget'),
    swing_paper_only=_g('תנודה קצרה: בכסף אמיתי על הנייר בלבד', 'user'), swing_needs_confirm=_g('תנודה קצרה: ממתינה למשפט האישור שלה', 'user'), swing_share_cap=_g('תנודה קצרה: תקרת נתח מהחשבון', 'risk', kind='cut'),
    # the lab, the short
    lab_share_cap=_g('כללי מעבדה: תקרת הנתח הכולל', 'risk', kind='cut'), short_spot=_g('חלון שורט: בספוט אין שורט', 'exchange'),
    # the harvest
    hv_paused=_g('קציר טווח: מושהה', 'user'), hv_not_real=_g('קציר טווח: לא בכסף אמיתי', 'user'), hv_stop=_g('קציר טווח: תקרת ההפסד', 'risk', 'hv_stop'), hv_gate_closed=_g('קציר טווח: השער היומי סגור', 'model'),
    hv_no_vol=_g('קציר טווח: אין תנודתיות של 30 יום', 'data'), hv_all_lots=_g('קציר טווח: כל המנות פתוחות', 'budget'), hv_test_fail=_g('קציר טווח: המבחן שנקבע מראש לא עובר במחיר של היום', 'rule'), hv_no_cash=_g('קציר טווח: אין מזומן למנה', 'budget'), hv_backoff=_g('קציר טווח: המתנה אחרי דחייה', 'exchange'),
    hv_daycap=_g('קציר טווח: תקרת הפקודות היומית', 'budget'), hv_btc_held=_g('קציר טווח: הביטקוין מוחזק בפקודה אחרת', 'budget'),
    churn=_g('קנייה-וביטול: פקודות שבוטלו בלי מילוי (V0.02)', 'rule'),
    net_conflict=_g('פקודה הוחזקה: מסלול אחר שלח באותו מחזור פקודה הפוכה שחוצה את המחיר (V0.03)', 'rule'),
    # V0.06
    core_band=_g('ליבה: הפער מ-V7 בתוך רצועת 2% (כמו V7 הקפוא)', 'rule'), cliff=_g('השווי קרוב לצוק: צעד של V7 קטן מהמינימום של הבורסה', 'exchange'),
    fee_changed=_g('העמלה שהבורסה מצהירה עליה השתנתה', 'exchange'), halt_entry=_g('עצירת כניסות בלבד (יציאות מותרות)', 'risk'),
    kill_switch=_g('מתג עצירה אוטומטי: פעילות חריגה (פקודות, דחיות, יתרה או פער מחיר)', 'risk'), onchain_hold=_g('נתוני on-chain ישנים: היעד המלא האחרון מוחזק', 'data'),
    # the engine's own gates (read from the minute snapshots; the executor never sees them)
    cost_gate=_g('שער העלות: התנועה הצפויה קטנה מעלות סבב', 'model'), loop_shadow=_g('שיטה במעגל רצה בצל בלבד', 'model'),
    # the error loop
    lesson_block=_g('לקח חוסם כניסות', 'lesson', 'lessons'), lesson_size=_g('לקח: גודל מוקטן', 'lesson', 'lessons', kind='cut'),
    # V0.11 (stage 0, B1): the books could not be written before a new buy (S0-01, live.safety.wal_place); a buy of the same sleeve was not
    # found on the exchange and is still unresolved, so no new buy is sent until it is (S0-10, live.safety.lost_hold)
    wal_fail=_g('הספרים לא נשמרו לפני שליחת קנייה: הקנייה לא נשלחה', 'data'), lost_wait=_g('קנייה קודמת של המסלול לא נמצאה בבורסה: ממתין שתתברר', 'exchange'),
    # V0.11 (B1 fix round): the books were read from an older copy of the state file, so no new buy until the orders sent after it were looked for
    # on the exchange (live.safety.state_gen_hold)
    state_fallback=_g('הספרים נקראו מעותק קודם של קובץ המצב: אין קנייה חדשה עד שהפקודות שנשלחו אחריו נבדקות', 'data'),
    # V0.11 last look (live.safety.own_rest_counts): an order of the same sleeve and side that the books do not have rests there, or has just ended
    own_rest=_g('פקודה קודמת של המסלול לאותו צד, שהספרים לא מכירים, פתוחה בבורסה או הסתיימה עכשיו: ממתין לסוף שלה', 'exchange'),
    # V0.11 (stage 0, B3): a sleeve whose size is under one order the exchange takes at this account size (S0-08, live.safety.fit_min); a range buy
    # refused or not sent is tried again in its window (S0-08, live.safety.bid_window_retry)
    sleeve_dormant=_g('מסלול רדום: הגודל שלו מתחת למינימום של הבורסה בגודל החשבון הזה', 'budget'), bid_retry=_g('קניית טווח: ההצבה לא יצאה, תנוסה שוב באותו חלון', 'exchange'),
    # V0.11 (stage 0, B4): the dollars on the exchange differ from the bot's dollar books by more than max(0.25$, 0.2% of the value) (S0-09,
    # live.safety.usd_reconcile). A warning written to the ledger; it stops and cuts nothing
    usd_drift=_g('הדולרים בבורסה שונים מהספרים של הבוט (אזהרה בלבד)', 'risk'),
    # V0.11 (stage 0, B5): the guards of a step raised, so new buys wait until they pass again (S0-16, live.safety.guards_failclosed); the
    # lessons part of the plan could not be read, so the sleeves other than the core take no new entries (S0-15, live.safety.plan_parts_gate)
    pause_guards=_g('השהיה: בדיקות הבטיחות של הצעד נכשלו', 'data', 'pause_guards'), lessons_error=_g('מעגל הטעויות לא נקרא: אין כניסות חדשות במסלולים שאינם הליבה', 'lesson', 'lessons'),
    # V0.11 stage 1, batch F4: the account loss stop of the real-money sleeves and the deviations from V7ns (FB-16, live.safety.loss_stop):
    # loss_stop when it enforces (only after the owner's click), loss_stop_would in shadow (what it would have denied, priced like any gate);
    # dollars of the account that no open order, sleeve, request or chase owns (FB-20, live.safety.usd_owners; a warning only)
    loss_stop=_g('עצירת הפסד בחשבון: השרוולים בכסף אמיתי לא נכנסים (הירידה מול V7ns עברה את הגבול)', 'risk'),
    # F4 fix round: kind 'would' (section 0.2: a shadow record of what it would have denied; priced in the ledger, never 'signal_blocked' in the
    # gap) and kind 'note' (a record that is no gate at all: not priced, not in the gap): the breach itself and the dollars with no owner
    loss_stop_would=_g('עצירת הפסד בחשבון (צל): הייתה עוצרת כניסה של השרוול', 'risk', kind='would'),
    loss_stop_breach=_g('עצירת הפסד בחשבון: הירידה מול V7ns עברה את הגבול (רישום, לא חסימה)', 'risk', kind='note'),
    usd_no_owner=_g('דולרים בחשבון בלי בעלים (לא פקודה, לא מסלול, לא בקשה; אזהרה בלבד)', 'risk', kind='note'),
    # V0.11 stage 1, batch MB1A: what the trading states (M3, a later batch) would do, recorded while they are not built (shadow; nothing is
    # blocked): the guard state rebuilt after a fallback to an older copy (M7, guard_fallback), a demand of the guardian or the engine (M7),
    # the running code or settings not approved (T4, enforce.manifest_guard)
    guard_fallback_would=_g('(צל) מצב השומרים נבנה מעותק קודם ומהיומן: היה עובר להקטנה בלבד עד אישורך', 'data'),
    demand_would=_g('(צל) דרישה של השומר או המנוע להקטנת סיכון: הייתה חוסמת כניסות חדשות', 'risk'),
    manifest_would=_g('(צל) הקוד או ההגדרות שרצים לא אושרו: היה ממתין לאישורך (או עוצר), בלי כניסות חדשות', 'user'),
    # V0.11 stage 1, batch H61 (task 61): a buy of the harvest ladder that the R3 test gate (hv_test_fail) skipped, as the ladder's paper twin
    # bought it on live prices (live.safety.hv_gate_ledger): one what-would-have-happened record per skipped lot, with its dollars and fill price.
    # H61 fix round: kind 'would' (as loss_stop_would): priced in the ledger, never a gate of a lost rise (it split hv_test_fail's dollars in half)
    hv_test_would=_g('(צל) קציר טווח: קנייה של הסולם שהמבחן R3 עצר (מה שהייתה קונה)', 'rule', kind='would'))
# V0.11 stage 2, batch S2A (M2): the pre-trade gate's codes (pretrade.HE, one per reason; the gate's own Hebrew), each as a gate it enforces
# (only once the owner turned enforce.gate and that check's sub-switch on) and as a shadow record of what it would have denied, waited or cut
# ('_would': priced in the ledger, never a gate of a lost rise); gate_na: a check whose provider or stage-0 item is missing in this build
# (a note: it denies nothing and passes nothing in silence). M3 / M10 (enforce.states, enforce.post_trade): their shadow records.
_GATE_LAYER = dict(state='risk', plan='data', safety='data', exch='exchange', side_size='rule', inflight='rule', budget='budget', cash='budget', exposure='risk', dup_intent='rule',
                   collar='data', flow='risk', venue='exchange', clock='data', envelope='rule', pair='exchange')
try:
    import pretrade as _PT
    for _c, _h in _PT.HE.items():
        _l = _GATE_LAYER.get(_PT.CODE_CHECK.get(_c, 'safety'), 'risk')
        GATES[_c] = _g('שער לפני פקודה: ' + _h, _l, kind='cut' if _c in ('G_CUT', 'G_STOP_INV') else 'block')
        GATES[_c + '_would'] = _g('(צל) שער לפני פקודה: ' + _h, _l, kind='would')
except Exception:          # the report never fails on the gate module (the gate codes then show as unregistered, as an old version's would)
    pass
GATES.update(
    gate_ctx=_g('שער לפני פקודה: בניית ההקשר שלו נכשלה (השורה בפרטים); קנייה מוחזקת רק כש-gate.safety אוכפת, יציאות ממשיכות', 'data', kind='note'),          # V0.11 S2B third fix round
    gate_na=_g('שער לפני פקודה: בדיקה שהספק שלה עוד לא קיים בגרסה הזו ("לא רלוונטי", לא עוברת בשקט)', 'rule', kind='note'),
    state_would=_g('(צל) מצבי המסחר: היה עובר מצב (הקטנה בלבד או עצור), רישום בלבד', 'risk', kind='would'),
    restart_budget_would=_g('(צל) תקציב ההפעלות מחדש נגמר: היה עובר להקטנה בלבד (יציאות ממשיכות)', 'data', kind='would'),
    resume_cap_would=_g('(צל) תקרת החידושים האוטומטיים: החידוש הבא היה ממתין לך', 'data', kind='note'),
    resume_owner_would=_g('(צל) סיבה של כלל כסף הסתיימה בשלב 0 בלי אישור שלך: מצבי המסחר היו ממתינים לאישור שלך', 'risk', kind='note'),
    mon_terminal=_g('מעקב זמנים: פקודה שמוסיפה סיכון לא הגיעה למצב סופי בזמן (התראה)', 'exchange', kind='note'),
    mon_buy_after_halt=_g('מעקב זמנים: קנייה נשלחה אחרי עצירה בלי חידוש שלך (התראה)', 'risk', kind='note'),
    mon_decision_late=_g('מעקב זמנים: החלטת ליבה לא בוצעה בחלון שלה (התראה)', 'rule', kind='note'),
    mon_core_stuck=_g('מעקב זמנים: הליבה לא הצליחה לחשב את עצמה יותר מ-5 דקות ואין יציאה שמחכה (התראה לבעלים)', 'rule', kind='note'),
    late_target_would=_g('(צל) הערך של V7 להיום הגיע אחרי יעד מוחזק והוא נמוך יותר: מה הליבה הייתה מוכרת מיד', 'rule', kind='note'),
    mon_exit_blocked=_g('יציאות לעולם לא נחסמו: יציאה לא יצאה בזמן בלי סיבה פיזית (התראה לבעלים)', 'risk', kind='note'),
    mon_exit_attempts=_g('מעקב זמנים: יותר ניסיונות יציאה ממה שהקצב מסביר (התראה, לא חסימה)', 'exchange', kind='note'),
    mon_recon=_g('התאמה מול הבורסה: הרצוי שונה ממה שיש בבורסה יותר ממנה (התראה)', 'risk', kind='note'))
# V0.11 stage 2, batch S2D (B5, X7): what the engine's security checks would do (enforce.security_act 'shadow': lines in the ledger only)
GATES.update(
    would_sec_reducing=_g('(צל) אבטחה: בלי אישור הרשאות המפתח 7 ימים, החשבון היה עובר להקטנה בלבד', 'risk', kind='would'),
    would_sec_halt=_g('(צל) אבטחה: פעילות מחוץ לביטקוין ודולר בחשבון שאושר "ביטקוין ודולר בלבד": החשבון היה נעצר', 'risk', kind='would'),
    would_sec_refuse=_g('(צל) אבטחה: הפעלת כסף אמיתי בלי אישור הרשאות המפתח הייתה נדחית', 'risk', kind='would'))
# V0.11 stage 2, batch S2B (B3): the collar's Bitstamp-alone variant (O7, a shadow record beside the gate's own), the velocity hold's real jump, the
# venue ladder's episodes and its L2 alert and freeze, the fee watchdog, the jump sentinel (records only), the flow brake's and the turnover cap's
# would-REDUCING and what M5 (d) would change in the kill switch. The gate's own codes (G_COLLAR_*, G_VELOCITY, G_STALE_QUOTE, G_FLOW,
# G_CONSERVATION, G_HEADROOM) are registered from pretrade.HE above.
GATES.update(
    collar_bs_would=_g('(צל) רצועת המחיר, גרסת Bitstamp לבד: הייתה נדחית (גרסה לצד, לא השער עצמו)', 'data', kind='would'),
    collar_weak_would=_g('(צל) רצועת המחיר נבדקה עם מקור חיצוני אחד בלבד (פער של CEX.IO לבד נראה בחצי מגודלו)', 'data', kind='note'),
    collar_jump=_g('רצועת המחיר: קפיצה אמיתית בזירות הייחוס; קניות המסלולים היו ממתינות (הליבה לא)', 'data', kind='note'),
    venue_na=_g('סולם הזירה: אין מחיר משתי זירות הייחוס, ולכן L1a, L1b ו-L2a לא נבדקים ("לא רלוונטי", לא עובר בשקט)', 'data', kind='note'),
    venue_l1a=_g('סולם הזירה L1a: מחיר ישן של CEX.IO עם פער (שלמות נתונים, רישום)', 'exchange', kind='note'),
    venue_l1b=_g('סולם הזירה L1b: פער שעתי מול שתי זירות הייחוס (שלמות נתונים, רישום)', 'exchange', kind='note'),
    venue_l1c=_g('סולם הזירה L1c: מרווח רחב שלוש שעות (אירוע איכות זירה, רישום)', 'exchange', kind='note'),
    venue_l2a=_g('סולם הזירה L2a: פער מתמשך (התראה לבעלים עם רשימת היציאה)', 'exchange', kind='note'),
    venue_l2=_g('סולם הזירה L2: התראה לבעלים עם רשימת היציאה (לא מוכר, לא מושך)', 'exchange', kind='note'),
    venue_l2d=_g('שומר העמלה (L2d): נמדדה עמלה מעל 0 במילוי (התראה, לא משנה פקודה)', 'exchange', kind='note'),
    venue_freeze_would=_g('(צל) סולם הזירה L2: היה מקפיא קניות חדשות (הקטנה בלבד)', 'exchange', kind='would'),
    sentinel_glitch=_g('זקיף הקפיצות: תקלה ב-CEX.IO בלבד (רישום בלבד)', 'data', kind='note'),
    sentinel_jump=_g('זקיף הקפיצות: קפיצה אמיתית בשתי זירות (רישום בלבד)', 'data', kind='note'),
    sentinel_na=_g('זקיף הקפיצות: אין תנודתיות צפויה מהמנוע ("לא רלוונטי", לא עובר בשקט)', 'data', kind='note'),
    flow_brake_would=_g('(צל) בלם הזרימה: היה עובר להקטנה בלבד (שליחות מול אישורים)', 'risk', kind='would'),
    turnover_would=_g('(צל) תקרת המחזור היומי: היה עובר להקטנה בלבד', 'risk', kind='would'),
    kill_exits_would=_g('מתג העצירה ספר ניסיונות יציאה: בלי הם (M5 d) הוא לא היה נדלק (רישום)', 'risk', kind='note'))
# V0.11 stage 2, batch S2C (B4). M8, the crash-consistent send path: a buy that waits for a lookup of an earlier order of its intent (enforced, priced
# like any delay), an exit that sends nothing in a step because the balance shows the lost one did its work (no gate: the exit watchdog counts
# it), an order that moved to a state it may not (an alarm), a buy unknown for too long (its sleeve would go to REDUCING).
GATES.update(
    G_LOOKUP_WAIT=_g('קנייה ממתינה לתשובה של הבורסה על פקודה קודמת של אותה כוונה (בדיקה לפני שליחה חוזרת)', 'exchange'),
    wait_missed=_g('כניסה שהמתינה (לתשובה של הבורסה, לקריאת הפקודות, להשהיה קצרה) עד שהזמן שלה עבר, ולא נשלחה באיחור', 'exchange'),
    exit_resend_wait=_g('מכירה חוזרת לא יצאה בצעד הזה: היתרה מראה שהקודמת כנראה בוצעה, או שהיא עוד לא נענתה (רישום; שומר היציאות סופר)', 'exchange', kind='note'),
    late_fill_seen=_g('היתרה בבורסה מראה מילוי של פקודה שהסתיימה, לפני שהרשומה שלה מראה אותו; הפקודה הבאה הוקטנה בו (רישום)', 'exchange', kind='note'),
    G_ORDER_FSM_would=_g('(צל) מצבי פקודה: מעבר שאסור לפקודה (מילוי אחרי סיום, כמות שירדה); אזעקה בלבד', 'exchange', kind='note'),
    G_UNKNOWN_would=_g('(צל) תוצאה של קנייה לא ידועה יותר מכמה דקות: המסלול היה עובר להקטנה בלבד', 'exchange', kind='would'),
    # T1, the controllers of the sleeves: a buy its controller held ('on', or a sleeve the owner stopped) and what it would have held; the moves
    # themselves are notes (no order); T5, the harm monitors: a proposal
    sleeve_ctl=_g('הבקר של המסלול: אין כניסות חדשות (הקטנה בלבד, צל, או עצור)', 'risk'), sleeve_ctl_would=_g('(צל) הבקר של המסלול: הכניסה הייתה נדחית', 'risk', kind='would'),
    sleeve_reducing=_g('הבקר של המסלול: עבר להקטנה בלבד אחרי תקלות', 'risk', kind='note'), sleeve_reducing_would=_g('(צל) הבקר של המסלול: היה עובר להקטנה בלבד אחרי תקלות', 'risk', kind='note'),
    sleeve_budget=_g('הבקר של המסלול: תקציב ההפסד נגמר, עצור עד שתפעיל מחדש', 'risk', kind='note'), sleeve_budget_would=_g('(צל) הבקר של המסלול: תקציב ההפסד נגמר, היה נעצר', 'risk', kind='note'),
    harm_would=_g('שומר הנזק: סטייה מ-V7ns שמזיקה; הצעה להוריד אותה (רק בתשובה שלך)', 'risk', kind='note'))
# V0.11 stage 2, batch S2E: a buy of a module the owner moved to shadow; the harvest's cash held out of the core until his release, and what the hold would have held;
# an act of the loop or the authority on real money that waits for his answer (enforce.demote_by_owner, enforce.raise_by_owner on), or that was made without it (shadow); the acts: proposals.AUTO
GATES.update(
    module_shadow=_g('המסלול הועבר לצל בלחיצה שלך: אין קניות חדשות בכסף אמיתי', 'user'),
    hv_cash_held=_g('הכסף של הקציר נשמר בצד ולא עבר לליבה: ממתין לאישור שחרור שלך', 'user', kind='note'),
    hv_move_cash_would=_g('(צל) כסף של הקציר עבר לליבה בלי אישור שחרור; עם המתג על on הוא היה נשמר בצד', 'user', kind='note'),
    demote_wait=_g('הורדת סיכון של הלולאה או של הסמכות לא בוצעה: היא ממתינה כהצעה לתשובה שלך', 'user', kind='note'),
    raise_wait=_g('העלאת סיכון של הלולאה או של הסמכות לא בוצעה: היא ממתינה כהצעה לאישור שלך', 'user', kind='note'), raise_auto=_g('הלולאה או הסמכות העלו סיכון לבד; עם המתג raise_by_owner על on זו הייתה הצעה', 'user', kind='note'),
    demote_auto=_g('הלולאה או הסמכות הורידו סיכון לבד; עם המתג demote_by_owner על on זו הייתה הצעה', 'user', kind='note'))
# V0.11 stage 2, batch S2F (fix round): one row a decision day of the glide dial in shadow (enforce.glide): what the core would hold less, in dollars and in percent of the
# account. A note: it holds back exposure that is already there, not an entry, and the ledger's what-if would charge a buy and a sale for every day of it
GATES.update(
    glide_would=_g('(צל) חוגת הגלישה: כמה הליבה הייתה קטנה יותר בגללה (שורה אחת ליום החלטה)', 'user', kind='note'))
# (second fix round) a day on which the expectation floors read at the days since the last starting point (live.safety.expect_perf_base) would have stopped entries or warned, and the
# floors in force did not. A note: nothing was held back
GATES.update(
    expect_base_would=_g('(צל) רצפת הציפייה לפי נקודת ההתחלה האחרונה הייתה עוצרת כניסות או מזהירה, והרצפה שבתוקף לא (שורה אחת ליום)', 'risk', kind='note'))
RELAXABLE = tuple(sorted(k for k, v in GATES.items() if v['relax']))
STAGES = ('no_signal', 'signal_blocked', 'sized_down', 'placed_unfilled', 'exit_early', 'exit_late', 'captured')
STAGE_HE = dict(no_signal='אף חלק לא הציע כניסה', signal_blocked='הייתה כוונה ושער חסם אותה', sized_down='נשלחה פקודה קטנה מהמבוקש', placed_unfilled='פקודה הוצבה ולא התמלאה',
                exit_early='נכנס ויצא מוקדם מדי', exit_late='נכנס ויצא מאוחר מדי', captured='נתפס')
# the sentences of the versions before the codes (events and the missed report's reasons) -> the same codes, first match wins
_TEXT = (('מתחת לתקרת החשיפה', 'cap_room'), ('תקרת החשיפה', 'cap_unknown'), ('בדיקות הבטיחות של הצעד נכשלו', 'pause_guards'), ('מעגל הטעויות לא נקרא', 'lessons_error'), ('לא בוצע: התנודה הקצרה בכסף אמיתי כבויה', 'swing_needs_confirm'), ('ממתינה למשפט שלה', 'swing_needs_confirm'), ('רק עם safety.swing_real', 'swing_paper_only'), ('מתחת לסף', 'swing_below_theta'), ('האות ישן', 'swing_stale'),
         ('המזומן שמור לקניית הטווח', 'swing_cash_reserved'), ('כלל A1', 'rule_a1_core0'), ('כלל A2', 'rule_a2_cap'), ('כלל D1', 'rule_d1_surprise'), ('קנייה ממתינה עד אחרי', 'event_window'),
         ('אין מספיק דולרים פנויים', 'no_cash'), ('תקציב הקריאות', 'api_budget'), ('מתחת למינימום של הבורסה', 'exch_min'), ('הבורסה דחתה', 'exch_reject'), ('הפקודה נדחתה', 'exch_reject'),
         ('לא מעגלים לפקודה', 'core_min_flip'), ('נצבר; יבוצע כשיגיע', 'core_gap_small'), ('הקנייה הוקטנה', 'size_cut'), ('הסכום הוקטן', 'size_cut'), ('רצפת הציפייה', 'halt_expect'), ('רשות הסיכון', 'risk_block'),
         ('שעון', 'dq_entry'), ('מצב הפקודות בבורסה לא אושר', 'sync_unconfirmed'), ('הבורסה לא עונה', 'pause_api'), ('אין מחיר חי', 'pause_feed'), ('התוכנית מהמנוע ישנה', 'pause_plan'), ('איכות הנתונים', 'pause_dq'),
         ('רחוק', 'pause_price'), ('תקרת הפקודות היומית', 'pause_daycap'), ('תקרת פקודות יומית', 'pause_daycap'), ('תקרת ההפסד', 'hv_stop'), ('השער היומי', 'hv_gate_closed'), ('שער העלות סגור', 'cost_gate'),
         ('המסחר האמיתי כבוי', 'acct_off'), ('מצב צל', 'acct_off'), ('מצב הצללה', 'acct_off'), ('אין חשבון אמיתי', 'acct_no_keys'), ('חלון השורט', 'short_spot'), ('בספוט אין שורט', 'short_spot'),
         ('V7 משנה יעד רק', 'core_target_zero'), ('V7 לא סוחר בתנודות', 'core_target_zero'), ('אין קניית טווח פתוחה', 'bid_no_level'), ('רץ בצל', 'loop_shadow'), ('לקח', 'lesson_block'), ('עצירה', 'halt_other'))


def code_of_text(text):
    """the gate code of a sentence written before the codes existed; None when no rule matches (it is then counted as 'no code')"""
    s = str(text or '')
    return next((c for k, c in _TEXT if k in s), None)


def _r(x, d=4): return None if x is None or not np.isfinite(x) else round(float(x), d)
def _iso(t): return time.strftime('%Y-%m-%d %H:%M', time.gmtime(float(t)))
def _f(x, d=None):
    try:
        v = float(x); return v if v == v else d
    except Exception: return d


def _accounts(home):
    d = os.path.join(home, 'state')
    try: return sorted((('main' if x == 'live' else x[5:]), os.path.join(d, x)) for x in os.listdir(d) if x == 'live' or x.startswith('live_'))
    except Exception: return []


# ---------------------------------------------------------------- reading
def read_blocks(home, t0=None, t1=None, accts=None):
    """the executor's block lines of every account between t0 and t1 (epoch seconds), sorted by time. A broken line is skipped and counted."""
    out = []; bad = 0
    for name, d in _accounts(home):
        if accts and name not in accts: continue
        bd = os.path.join(d, 'blocks')
        try: files = sorted(f for f in os.listdir(bd) if f.endswith('.jsonl'))
        except Exception: files = []
        for f in files:
            try:
                y, m = int(f[:4]), int(f[5:7]); a = dt.datetime(y, m, 1, tzinfo=dt.timezone.utc).timestamp(); b = dt.datetime(y + (m == 12), m % 12 + 1, 1, tzinfo=dt.timezone.utc).timestamp()
                if (t1 is not None and a >= t1) or (t0 is not None and b <= t0): continue
            except Exception: pass
            try:
                with open(os.path.join(bd, f), encoding='utf-8') as fh:
                    for ln in fh:
                        try: r = json.loads(ln)
                        except Exception: bad += 1; continue
                        t = _f(r.get('t'))
                        if t is None or (t0 is not None and t < t0) or (t1 is not None and t >= t1): continue
                        r['acct'] = r.get('acct') or name; out.append(r)
            except Exception: bad += 1
    out.sort(key=lambda r: r['t']); return out, bad


def read_journal(home, t0=None, t1=None, accts=None):
    """every account's journal rows (place, fill, reject ...) between t0 and t1: dict(t, acct, mode, kind, sleeve, side, qty, price, usd, fee, cid, cycle)"""
    out = []
    for name, d in _accounts(home):
        if accts and name not in accts: continue
        try:
            with open(os.path.join(d, 'journal.csv'), encoding='utf-8', newline='') as fh:
                for r in csv.DictReader(fh):
                    try: t = dt.datetime.strptime(r['t'][:19], '%Y-%m-%d %H:%M:%S').replace(tzinfo=dt.timezone.utc).timestamp()
                    except Exception: continue
                    if (t0 is not None and t < t0) or (t1 is not None and t >= t1): continue
                    out.append(dict(t=t, acct=name, mode=r.get('mode'), kind=r.get('kind'), sleeve=r.get('sleeve'), side=r.get('side'), qty=_f(r.get('qty')), price=_f(r.get('price')), usd=_f(r.get('usd')), fee=_f(r.get('fee'), 0.),
                                    cid=r.get('cid'), cycle=r.get('cycle') or ''))
        except Exception: pass
    out.sort(key=lambda r: r['t']); return out


def legacy_blocks(home, t0=None, t1=None):
    """the time before the codes: the daily missed reports' reasons (missed.gate_reasons, taken from the minute snapshot of each moment)
    as block lines with the same codes. A sentence no rule knows gets code None and is counted, not dropped."""
    out = []; d = os.path.join(home, 'state', 'missed'); unknown = 0
    try: files = sorted(f for f in os.listdir(d) if f.endswith('.json') and len(f) == 15)
    except Exception: files = []
    for f in files:
        try: rep = json.load(open(os.path.join(d, f), encoding='utf-8'))
        except Exception: continue
        for r in rep.get('rows') or []:
            t = _f(r.get('t'))
            if t is None or (t0 is not None and t < t0) or (t1 is not None and t >= t1) or r.get('window') != '1h': continue      # one window size, so a moment is not counted four times
            for w in r.get('why') or []:
                c = code_of_text(w); unknown += c is None
                out.append(dict(t=t, ts=_iso(t), acct='main', mode='live', cycle='', sleeve='*', side='buy', code=c or 'no_code', want_usd=None, got_usd=0., px=None, text=str(w)[:240], legacy=True))
    out.sort(key=lambda r: r['t']); return out, unknown


# ---------------------------------------------------------------- the exit that is measured, and what would have happened
def exit_plan(summ, sleeve, usd=100., sleeve_tf=None):
    """the exit a blocked entry of this sleeve is judged with: the frame the sleeve works in (stamp.SLEEVE_TF), its length as the horizon,
    and the realizable percent measure.py found for that frame and order size - when there is none, the close at the end of the frame."""
    tf = (sleeve_tf or SP.SLEEVE_TF).get(sleeve) or '1d'; p = None; why = 'אין מדידה שמורה: יציאה בסגירת סוף הטווח'
    try:
        r = ME.realizable(summ, tf, usd, kind='open') if summ else None
        if r and r.get('best'): p = float(r['best']['p']) / 100.; why = f"האחוז הנמדד של {TF.HE.get(tf, tf)}: {r['best']['p']}%"
        elif r: why = 'אין אחוז בר-מימוש לטווח ולגודל הזה: יציאה בסגירת סוף הטווח'
    except Exception: pass
    return dict(tf=tf, horizon_min=int(TF.LEN_MIN[tf]), p=p, basis=why)


def whatif(M, t, C, usd=100., horizon_min=1440, p=None, side='buy'):
    """What the blocked order would have done, from the minutes AFTER second t only. buy: in at the open of the first minute after t, out
    by a limit at entry*(1+p) when p is given and the price trades through it, else at the close of the last minute of the horizon; net of
    the round-trip cost at this order size. sell: the fall that selling at that open would have avoided over the horizon, less one side's
    cost. Returns None while the minutes of the whole horizon are not there yet (nothing is graded on a part of its window)."""
    em = M['em']; m0 = int(t // 60) + 1; i0 = int(np.searchsorted(em, m0)); end = m0 + int(horizon_min)
    if i0 >= len(em) or int(em[-1]) < end - 1: return None
    i1 = int(np.searchsorted(em, end)); e = float(M['o'][i0])
    if i1 <= i0 or not e > 0: return None
    h = M['h'][i0:i1]; l = M['l'][i0:i1]; last = float(M['c'][i1 - 1]); mfe = float(h.max()) / e - 1.; mae = float(l.min()) / e - 1.
    if side == 'sell':
        ret = last / e - 1.; cost = C.side(usd, taker=True, out=True)
        return dict(t_in=int(em[i0]) * 60, entry=e, t_out=int(em[i1 - 1]) * 60 + 60, exit=last, hit=False, gross=-ret, cost=cost, net=-ret - cost, mfe=mfe, mae=mae)
    hit = False; j = i1 - i0 - 1; ex = last
    if p is not None and p > 0:
        w = np.flatnonzero(h > e * (1. + p))
        if len(w): hit = True; j = int(w[0]); ex = e * (1. + p)
    gross = ex / e - 1.; cost = C.limit_exit(usd) if hit else C.market_exit(usd)
    return dict(t_in=int(em[i0]) * 60, entry=e, t_out=int(em[i0 + j]) * 60 + 60, exit=ex, hit=hit, gross=gross, cost=cost, net=gross - cost, mfe=mfe, mae=mae)


def intervals(blocks, slack=300.):
    """when each (account, code, sleeve) was blocking: a line opens an interval, its heartbeats extend it; [first, last + slack]"""
    out = {}
    for r in blocks:
        k = (r.get('acct'), r.get('code'), r.get('sleeve')); L = out.setdefault(k, [])
        if r.get('hb') and L and (r['t'] - L[-1][1] <= 3600. + 2 * slack or abs((_f(r.get('since'), -1.)) - L[-1][0]) <= 1.): L[-1][1] = r['t'] + slack      # the heartbeat names the start of its episode
        elif L and r['t'] <= L[-1][1]: L[-1][1] = max(L[-1][1], r['t'] + slack)
        else: L.append([r['t'], r['t'] + slack])
    return out


# ---------------------------------------------------------------- the gate ledger
def ledger(blocks, M, C, summ=None, ref_usd=100., min_n=30, sleeve_tf=None):
    """Per gate code: its blocks, each one's what-if (buy side; the dollars are the ones the gate kept back, or ref_usd when the block had
    no size), the opportunities missed, the losses saved, the gate's net worth = saved - missed, and t on blocks whose windows do not
    overlap. verdict: 'saves' / 'costs' only when |t| clears the bar for the number of gates judged (measure.t_required)."""
    per = {}; ex_cache = {}
    iv = intervals(blocks)
    for r in blocks:
        code = r.get('code') or 'no_code'
        if code == 'size_cut' and len(r.get('parts') or []) == 1: code = r['parts'][0]
        g = per.setdefault(code, dict(rows=[], hb=0, lines=0, sleeves={}, accts={}))
        g['lines'] += 1; g['sleeves'][r.get('sleeve')] = g['sleeves'].get(r.get('sleeve'), 0) + 1; g['accts'][r.get('acct')] = g['accts'].get(r.get('acct'), 0) + 1
        if r.get('hb'): g['hb'] += 1; continue
        if (GATES.get(code) or {}).get('kind') == 'note': continue           # F4 fix round: a record, not a gate: nothing was kept back
        side = 'sell' if r.get('side') == 'sell' else 'buy'; want = _f(r.get('want_usd')); got = _f(r.get('got_usd'), 0.) or 0.
        usd = max(want - got, 0.) if want is not None else None; size = usd if usd else ref_usd
        if want is not None and usd is not None and usd < .005: continue                       # nothing was kept back
        ek = (r.get('sleeve'), CO_size(size))
        if ek not in ex_cache: ex_cache[ek] = exit_plan(summ, r.get('sleeve'), size, sleeve_tf)
        ex = ex_cache[ek]; w = whatif(M, r['t'], C, size, ex['horizon_min'], ex['p'], side) if M is not None else None
        g['rows'].append(dict(t=r['t'], acct=r.get('acct'), sleeve=r.get('sleeve'), side=side, usd=round(size, 2), assumed_usd=usd is None or not usd, w=w, tf=ex['tf']))
    hours = {}
    for (a, code, s), L in iv.items(): hours[code] = hours.get(code, 0.) + sum(b - a_ for a_, b in L) / 3600.
    judged = sum(1 for g in per.values() if sum(1 for x in g['rows'] if x['w'] and x['side'] == 'buy') >= min_n); bar = ME.t_required(max(judged, 1)); out = []
    # for the lessons loop: each graded block of a gate that a lesson may lift, as (time, what the blocked entry would have earned net)
    samples = {c: [[x['t'], round(x['w']['net'], 8)] for x in g['rows'] if x['w'] is not None and x['side'] == 'buy'][-2000:] for c, g in per.items() if c in RELAXABLE}
    for code, g in per.items():
        G = GATES.get(code) or dict(he='סיבה בלי קוד (נוסח ישן שלא זוהה)', layer='?', override=None, relax=False, kind='block')
        rows = [x for x in g['rows'] if x['w'] is not None and x['side'] == 'buy']; pend = sum(1 for x in g['rows'] if x['w'] is None); sells = [x for x in g['rows'] if x['side'] == 'sell' and x['w'] is not None]
        net_usd = np.array([x['w']['net'] * x['usd'] for x in rows], float); net = np.array([x['w']['net'] for x in rows], float)
        keep = []; last_out = -1.
        for i, x in enumerate(rows):                                                              # windows that do not overlap, for t
            if x['w']['t_in'] >= last_out: keep.append(i); last_out = x['w']['t_out']
        v = -net[keep] if len(keep) else np.array([], float); sd = float(v.std(ddof=1)) if len(v) > 1 else 0.; t = float(v.mean() / (sd / math.sqrt(len(v)))) if sd > 0 else None
        missed = float(net_usd[net_usd > 0].sum()) if len(net_usd) else 0.; saved = float(-net_usd[net_usd < 0].sum()) if len(net_usd) else 0.
        if len(keep) < min_n: verdict = 'מעט מדי מקרים'
        elif t is not None and t >= bar: verdict = 'השער חוסך כסף'
        elif t is not None and t <= -bar: verdict = 'השער עולה כסף'
        else: verdict = 'לא הוכרע'
        out.append(dict(code=code, he=G['he'], layer=G['layer'], layer_he=L_HE.get(G['layer'], G['layer']), kind=G['kind'], override=G['override'], relax=bool(G['relax']), lines=g['lines'], blocks=len(g['rows']), graded=len(rows), pending=pend,
                        hours=_r(hours.get(code, 0.), 1), usd_kept_back=_r(sum(x['usd'] for x in rows), 2), assumed_size=sum(1 for x in rows if x['assumed_usd']), missed_usd=_r(missed, 2), saved_usd=_r(saved, 2), value_usd=_r(saved - missed, 2),
                        mean_net_pct=_r(float(net.mean()) * 100, 4) if len(net) else None, hit_pct=_r(100. * sum(1 for x in rows if x['w']['hit']) / len(rows), 1) if rows else None, n_indep=len(keep), t=_r(t, 2), t_req=bar, verdict=verdict,
                        sells=len(sells), sell_value_usd=_r(sum(x['w']['net'] * x['usd'] for x in sells), 2) if sells else None, sleeves=g['sleeves'], accts=g['accts'], tf=sorted({x['tf'] for x in rows})))
    out.sort(key=lambda r: (r['value_usd'] if r['value_usd'] is not None else 0.))
    return dict(rows=out, judged=judged, t_req=bar, min_n=min_n, ref_usd=ref_usd, samples=samples,
                note='שווי השער = הפסדים שנחסכו פחות הזדמנויות שהוחמצו, על הדולרים שהשער עצר. מה-שהיה-קורה נמדד רק מהדקות שאחרי החסימה, ביציאה הנמדדת של אותו מסלול, אחרי עלות. שער הוא "עולה כסף" או "חוסך כסף" רק כש-t עובר את הרף למספר השערים שנשפטו.')


def CO_size(usd):
    """the measured order size a dollar amount is read at (the same rule as measure.size_key)"""
    try: return ME.size_key(None, usd)
    except Exception: return '100'


# ---------------------------------------------------------------- the opportunities and where each one was lost
def opportunities(M, C, usd=100., t_from=None, t_to=None):
    """every leg of the market between two minutes whose size is above one round-trip cost at this order size (the zigzag at a reversal
    of that cost): a rise is an opportunity of a spot account, its net = the rise less the cost; a fall is listed for the record (spot
    cannot short). cls: 'net' (under 5%), '5-10', '10+'. In hindsight: the upper bound, not what could be taken."""
    rt = C.limit_exit(usd); out = []
    for g in ME.legs(M, rt, t_from, t_to):
        pct = g['pct'] / 100.; up = pct > 0; a = abs(pct)
        if a <= rt: continue
        out.append(dict(t0=g['t0'], t1=g['t1'], a=g['a'], b=g['b'], up=bool(up), pct=round(pct * 100, 4), net_pct=round((a - rt) * 100, 4), cls='10+' if a >= .10 else ('5-10' if a >= .05 else 'net'), minutes=int(g['t1'] - g['t0'])))
    return out, rt


def attribute(opps, blocks, journal, acct=None, mode=None, usd=100., rt=.005, t_end=None):
    """Where each rise was lost, the furthest step it reached: no buy intent at all (no_signal); an intent a gate stopped
    (signal_blocked, with the codes); an order that went smaller than wanted (sized_down, kept as a flag when it then filled); an order
    that rested unfilled (placed_unfilled); a fill that left before half of what was still there (exit_early) or that sat through the
    top and gave it back (exit_late); captured. One account (acct) or all; mode filters the journal ('live' / 'shadow')."""
    J = [r for r in journal if (acct is None or r['acct'] == acct) and (mode is None or r.get('mode') == mode)]
    B = [r for r in blocks if (acct is None or r.get('acct') == acct) and r.get('side') != 'sell']
    iv = intervals(B); rows = []
    for o in opps:
        if not o['up']: rows.append(dict(o, stage='short_only', stage_he='ירידה: בספוט אין שורט', codes=['short_spot'], lost_usd=0., got_pct=None)); continue
        a, b = o['t0'] * 60., o['t1'] * 60.
        buys = [r for r in J if r['kind'] == 'fill' and r['side'] == 'buy' and a <= r['t'] < b and r.get('price')]
        places = [r for r in J if r['kind'] == 'place' and r['side'] == 'buy' and a <= r['t'] < b]
        codes = sorted({k[1] for k, L in iv.items() if any(x0 < b and x1 > a for x0, x1 in L)})
        cuts = [c for c in codes if (GATES.get(c) or {}).get('kind') == 'cut']
        hard = [c for c in codes if c not in cuts and (GATES.get(c) or {}).get('kind') not in ('would', 'note')]      # F4 fix round: a shadow record or a note blocked nothing
        net = o['net_pct'] / 100.; row = dict(o, codes=codes, sized_down=bool(cuts) and bool(buys or places))
        if buys:
            q = sum(r['qty'] or 0. for r in buys) or 1e-12; pb = sum((r['qty'] or 0.) * r['price'] for r in buys) / q; t_b = min(r['t'] for r in buys); avail = o['b'] / pb - 1.
            s_in = [r for r in J if r['kind'] == 'fill' and r['side'] == 'sell' and t_b < r['t'] < b and r.get('price')]
            s_out = [r for r in J if r['kind'] == 'fill' and r['side'] == 'sell' and r['t'] >= b and r.get('price')]
            if s_in: ps = sum((r['qty'] or 0.) * r['price'] for r in s_in) / (sum(r['qty'] or 0. for r in s_in) or 1e-12); got = ps / pb - 1.; stage = 'captured' if got >= .5 * avail else 'exit_early'; opn = False
            elif s_out: ps = s_out[0]['price']; got = ps / pb - 1.; stage = 'captured' if got >= .5 * avail else 'exit_late'; opn = False
            else: got = None; stage = 'captured'; opn = True                                      # still held when the report ends: not judged as late
            row.update(stage=stage, entry=round(pb, 2), avail_pct=_r(avail * 100, 4), got_pct=_r(got * 100, 4) if got is not None else None, open=opn,
                       lost_usd=_r(max(avail - (got if got is not None else avail), 0.) * usd, 4) if stage != 'captured' else 0.)
        elif places: row.update(stage='placed_unfilled', lost_usd=_r(net * usd, 4), got_pct=None)
        elif hard: row.update(stage='signal_blocked', lost_usd=_r(net * usd, 4), got_pct=None)
        elif cuts: row.update(stage='sized_down', lost_usd=_r(net * usd, 4), got_pct=None)
        else: row.update(stage='no_signal', lost_usd=_r(net * usd, 4), got_pct=None)
        row['stage_he'] = STAGE_HE[row['stage']]; rows.append(row)
    ups = [r for r in rows if r['up']]; by_stage = {s: dict(n=0, lost_usd=0., he=STAGE_HE[s]) for s in STAGES}; by_cls = {}; by_code = {}
    for r in ups:
        s = by_stage[r['stage']]; s['n'] += 1; s['lost_usd'] = round(s['lost_usd'] + (r['lost_usd'] or 0.), 4)
        c = by_cls.setdefault(r['cls'], dict(n=0, captured=0, net_pct_sum=0.)); c['n'] += 1; c['captured'] += r['stage'] == 'captured'; c['net_pct_sum'] = round(c['net_pct_sum'] + r['net_pct'], 4)
        if r['stage'] in ('signal_blocked', 'sized_down'):
            kc_ = [k for k in r['codes'] if (GATES.get(k) or {}).get('kind') not in ('would', 'note')]       # F4 fix round: the gates that did block
            for k in kc_:
                x = by_code.setdefault(k, dict(n=0, lost_usd=0., he=(GATES.get(k) or {}).get('he', k))); x['n'] += 1; x['lost_usd'] = round(x['lost_usd'] + (r['lost_usd'] or 0.) / max(len(kc_), 1), 4)
    return dict(rows=rows, n=len(ups), falls=len(rows) - len(ups), by_stage=by_stage, by_class=by_cls, by_code=dict(sorted(by_code.items(), key=lambda kv: -kv[1]['lost_usd'])),
                capture_pct=_r(100. * by_stage['captured']['n'] / len(ups), 2) if ups else None, usd=usd, round_trip_pct=_r(rt * 100, 4))


# ---------------------------------------------------------------- the daily job
def build(home, store=None, M=None, C=None, summ=None, days=30, now=None, usd=None, log=None, save=True, sleeve_tf=None, journal=None, blocks=None):
    """The gap report of the last `days` days: the gate ledger, the opportunities and where each was lost, per account that trades.
    The minutes come from the full-history store (histstore) or from M (dict em, o, h, l, c). Writes state/gap/latest.json."""
    log = log or (lambda *a: None); now = float(now or time.time()); t1 = now; t0 = now - days * 86400.
    C = C or CO.load(home); summ = summ if summ is not None else ME.load(home); usd = float(usd or ME.P0['ref_usd'])
    if M is None and store is not None:
        d0 = int(t0 // 86400) - 1; M = store.m1(d0, int(t1 // 86400) + 1)
    if M is None or len(M.get('em', ())) < 2: return dict(ok=False, why='אין נרות דקה לתקופה: המאגר המלא עוד לא נבנה (דף "היסטוריה מלאה")', at=_iso(now))
    if blocks is None: blocks, bad = read_blocks(home, t0, t1)
    else: bad = 0
    lg, unknown = legacy_blocks(home, t0, min(t1, blocks[0]['t']) if blocks else t1)                # the days before the first coded line
    allb = sorted(lg + list(blocks), key=lambda r: r['t']); J = journal if journal is not None else read_journal(home, t0, t1)
    led = ledger(allb, M, C, summ, ref_usd=usd, sleeve_tf=sleeve_tf); samples = led.pop('samples', {})
    lb_h = sum(r.get('hours') or 0. for r in led['rows'] if r['code'] in ('lesson_block', 'lesson_size'))
    opps, rt = opportunities(M, C, usd, int(t0 // 60), int(t1 // 60))
    accts = {}
    for name, d in _accounts(home):
        md = next((r.get('mode') for r in reversed(J) if r['acct'] == name), None) or next((r.get('mode') for r in reversed(allb) if r.get('acct') == name), None)
        a = attribute(opps, allb, J, acct=name, usd=usd, rt=rt); accts[name] = dict(mode=md, n=a['n'], by_stage=a['by_stage'], by_class=a['by_class'], by_code=a['by_code'], capture_pct=a['capture_pct'], rows=a['rows'][-400:])
    tot = attribute(opps, allb, J, usd=usd, rt=rt)
    big = [o for o in opps if o['up'] and o['cls'] != 'net']
    out = dict(ok=True, at=_iso(now), t=now, days=days, from_=_iso(t0), minutes=int(len(M['em'])), usd=usd, round_trip_pct=_r(rt * 100, 4), costs=C.view() if hasattr(C, 'view') else None,
               exits={s: exit_plan(summ, s, usd, sleeve_tf) for s in ('core', 'bid', 'swing', 'harvest', 'lab')}, ledger=led, samples=samples, lesson_block_share=_r(min(1., lb_h / (float(days) * 24.)) if days else 0., 4), blocks=dict(lines=len(blocks), legacy=len(lg), legacy_unknown=unknown, bad_lines=bad),
               opportunities=dict(n=tot['n'], falls=tot['falls'], big=len(big), by_stage=tot['by_stage'], by_class=tot['by_class'], by_code=tot['by_code'], capture_pct=tot['capture_pct'], rows=tot['rows'][-400:]), accounts=accts,
               headline=headline(led, tot),
               note='הזדמנות = עלייה שהנטו שלה אחרי עלות סבב חיובי, נמדדת בדיעבד (גבול עליון, אף שיטה לא יודעת את השפל והשיא מראש). הייחוס אומר היכן בשרשרת היא אבדה; פנקס השערים אומר כמה שווה כל שער לפי מה שקרה אחרי כל חסימה.')
    if save:
        d = os.path.join(home, 'state', 'gap'); os.makedirs(d, exist_ok=True); p = os.path.join(d, 'latest.json')
        with open(p + '.tmp', 'w', encoding='utf-8') as f: json.dump(out, f, ensure_ascii=False, default=str)
        os.replace(p + '.tmp', p)
    log(f"gap: {tot['n']} הזדמנויות, {len(allb)} שורות חסימה, {len(led['rows'])} שערים")
    return out


def headline(led, tot):
    """the three lines a person reads first"""
    L = []; st = tot['by_stage']; n = tot['n']
    if n: L.append(f"{n} עליות מעל עלות סבב בתקופה: " + ' · '.join(f"{STAGE_HE[s]} {st[s]['n']}" for s in STAGES if st[s]['n']))
    else: L.append('לא הייתה בתקופה עלייה מעל עלות סבב')
    cost = [r for r in led['rows'] if r['verdict'] == 'השער עולה כסף']; save_ = [r for r in led['rows'] if r['verdict'] == 'השער חוסך כסף']
    L.append('שערים שעולים כסף (מובהק): ' + (' · '.join(f"{r['he']} ({r['value_usd']:+.2f}$)" for r in cost) if cost else 'אין'))
    L.append('שערים שחוסכים כסף (מובהק): ' + (' · '.join(f"{r['he']} ({r['value_usd']:+.2f}$)" for r in save_) if save_ else 'אין'))
    return L


def view(home):
    try: return json.load(open(os.path.join(home, 'state', 'gap', 'latest.json'), encoding='utf-8'))
    except Exception: return dict(ok=False, why='דוח הפער עוד לא נבנה (רץ פעם ביום אחרי דוח הפספוסים)')


def digest(v):
    """a few lines for the AI brain and the export"""
    if not v or not v.get('ok'): return [(v or {}).get('why') or 'אין דוח פער']
    L = list(v.get('headline') or [])
    for r in (v.get('ledger') or {}).get('rows', [])[:5]: L.append(f"שער {r['code']} ({r['he']}): {r['blocks']} חסימות, החמיץ {r['missed_usd']}$, חסך {r['saved_usd']}$, שווי {r['value_usd']}$, t={r['t']} ({r['verdict']})")
    return L


def gates_view():
    """the registry as rows, for the page and the export"""
    return [dict(code=k, **v, layer_he=L_HE.get(v['layer'], v['layer'])) for k, v in GATES.items()]
