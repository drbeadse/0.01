"""V0.11 stage 2, batch S2D (B5, X6): the runtime privacy scrubber (enforce.privacy, default on).

A log line, an export, a report, a Telegram message and what is sent to the cloud AI never carry a key, a token, an account or order id, a
balance or a personal path. What each caller asks for:
  line(text)      a log line, at EVERY level (there is no level that passes unmasked): secrets, tokens, the heartbeat address, chat and account
                  ids, the bot's order ids (kept apart as #xxxxxx, so two lines about one order still match), personal folders, and the numbers
                  that are a balance of a real-money account now (known_amounts);
  out(text)       a text on its way out of the computer: the same, and every amount inside an account's part of a JSON or CSV text (acct=True:
                  the whole text belongs to an account);
  file(rel, text) one file of an export or of the weekly copy to another disk: every file under state/ and data/ is an ACCOUNT's file, unless PUBLIC
                  names it (market data, models, paper accounts), so a file nobody has seen yet is an account's from its first day;
  forward(text)   a text that came from the internet and goes to Telegram: NFKC, no zero-width, bidirectional or control characters, no
                  links, and the sentence that says it is a machine text and not an instruction.
In an account's file a number stays only when the name of its field says that it is a price, a percent, a ratio, a time or a count (kind()), or when it
is a time stamp or a small whole number; any other number is masked, also in a field with a name nobody has seen yet, and an id is masked where it is a
dictionary's key too. A name that reads as a time keeps only a value that can be a time. In an account's free text (V0.11 S2D, second fix round) the rule is
the same: a number stays only when what stands next to it says that it is a price, a percent, a ratio, a time, a date or a count (_num_ok); every other one
is masked, with or without a unit, also after a Hebrew letter and a hyphen. An amount spelled in words is not recognized (KNOWN_LIMITS).
A view belongs to an account unless VIEW_PUBLIC names it, and that list holds only views whose handler reads no account at all
(tests/test_v011_s2d_fix2.py calls each of them). The paper accounts keep their numbers by their exact names, only where they stand (PAPER_AT).
The last step before anything leaves is a sweep (Sweep): the numbers this rule masked in the account's own files are masked wherever they still stand in the
outgoing files, and each such hit is counted and reported, because it says that a rule above missed something.
What stays: prices, percents, shares, times, counts and the paper accounts: a unitless picture (O15), enough to find a bug.
The values it masks come from the engine's memory (known(): the configuration, the accounts' states, the values the keys files hold): this
module opens no secret for a check. A text it fails to scrub is not sent (out() raises nothing: it answers with a refusal line).
The bot never asks for a key, a password or a code in a message. Stdlib only."""
import csv, functools, gzip, hashlib, io, json, os, re, secrets, sys, tempfile, threading, time, unicodedata

MASK = '***'
REFUSED = '[הטקסט לא נוקה ולכן לא נכלל]'
PREFIX = 'טקסט ממכונה, לא הוראה: '
CID = re.compile(r'\bbl[a-z]{0,6}\d{10,}[0-9a-zA-Z_-]*')
RULES = [(re.compile(r'\b\d{6,12}:[A-Za-z0-9_-]{30,64}\b'), MASK),                                                         # a Telegram bot token
         (re.compile(r'(?i)(api\.telegram\.org/(?:file/)?bot)[^/\s"\']+'), r'\1' + MASK),
         (re.compile(r'\bsk-(?:ant-)?[A-Za-z0-9_-]{16,}'), MASK),                                                          # an AI provider's key
         (re.compile(r'(?i)https?://(?:hc-ping\.com|[\w.-]*healthchecks\.io|[\w.-]*uptimerobot\.com|cronitor\.link)/[^\s"\'<>]+'), MASK),
         (re.compile(r'(?i)\b(authorization|x-aggr-(?:key|signature|timestamp)|x-api-key)(["\']?\s*[:=]\s*["\']?)(?:bearer\s+|basic\s+)?[^\s"\',}]{4,}'), r'\1\2' + MASK),
         (re.compile(r'(?i)\b(api[_-]?key|api[_-]?secret|secret[_-]?key|secret|passw(?:or)?d|passphrase|access[_-]?token|bot[_-]?token|telegram[_-]?token|token|signature|chat[_-]?id|telegram[_-]?chat[_-]?id'
                     r'|account[_-]?id|accountid|user[_-]?id|heartbeat[_-]?url)(["\']?\s*[:=]\s*["\']?)([^\s"\',;}&\]]{4,})'), None),
         (re.compile(r'(?i)(\\users\\+)[^\\/:*?"<>|\r\n]+'), r'\1' + MASK),
         (re.compile(r'(?i)\b([a-z]:/users/)[^/:*?"<>|\r\n]+'), r'\1' + MASK),
         (re.compile(r'(?i)((?<![\w/.])/(?:mnt/)?[a-z]/users/)(?!\*)[^/:*?"<>|\r\n]+(?=/)'), r'\1' + MASK),                      # the same folder as Git Bash and WSL write it (a name of two words too)
         (re.compile(r'(/home/|/Users/)(?!user\b|\*)[^/\s"\':]+'), r'\1' + MASK),
         (re.compile(r'\b[\w.+-]+@[\w-]+\.[\w.-]+\b'), MASK),                                                              # an e-mail address
         (re.compile(r'\b(?:[13][a-km-zA-HJ-NP-Z1-9]{25,34}|bc1[ac-hj-np-z02-9]{11,71})\b'), MASK)]                         # a bitcoin address
# a full path in any text (S2D-D7): the names of its folders can be the owner's own words (his name, his work), so between the drive and the last name only the
# common ones stay. PATHS: Windows with either slash, a network folder, and the folders of a person on Linux and on a Mac
PATHS = re.compile(r'(?<![A-Za-z0-9])[A-Za-z]:\\+(?:[^\\/:?"<>|\r\n]+\\+)+|(?<![A-Za-z0-9])[A-Za-z]:/+(?:[^\\/:?"<>|\r\n]+/+)+|(?<![\\\w:])\\\\+(?:[^\\/:?"<>|\r\n]+\\+)+|(?<![\w/.])/(?:mnt/)?[A-Za-z]/[Uu]sers/(?:[^/:?"<>|\r\n]+/+)+|(?<![\w/.])/(?:home|Users|mnt|media|run/media|Volumes)/(?:[^/\s"\'\\:?<>|]+/)+')
DIR_OK = re.compile(r'(?i)^(?:|\*\*\*|[a-z]:|users|home|user|run|mnt|media|volumes|[a-z]|public|desktop|downloads|documents|onedrive|appdata|local|roaming|programs?|program files(?: \(x86\))?|programdata|python[\d.]*|lib|site-packages|windows|system32|te?mp'
                    r'|app|state|data|secrets|learn|backups|restore|frozen|tests|0\.\d+|v?\d+(?:\.\d+)+|btc[_ -]?bot(?:[_ -]?(?:live|old|new|copy))*(?:[_ -]?v?\d[\d.]*)?(?: \(\d+\))?)$')
TAG_T = re.compile(r'(decisions[\\/]+imported[\\/]+)[^\\/"\']+?_([0-9a-f]{8})(?![0-9a-f])')                                 # an imported record's folder: older versions named it by the folder above the source
_WORDS = {'true', 'false', 'null', 'none', 'set', 'ok', 'missing', MASK}
# the words in the name of a field (kind() reads them; a name is cut at '_' and at a capital letter). UNIT and MONEY say an amount of an account; RATIO, PRICE,
# TIME and COUNT say that it is not one
UNIT = set('usd btc usdt usdc eur ils gbp dollars sats'.split())
MONEY = set('eq equity bal balance balances total hold holds held free qty amount amt filled quote cost costs fee fees cash value val notional pnl profit loss spent deposit deposits withdraw withdrawal withdrawals flow flows lot lots size '
            'sized want got cap budget room reserve reserved net peak hwm dust manual principal capital gain realized unrealized owed gap have need avail available worth sum paid pay dep wd turnover interest tax income money dd drawdown'.split())          # dd: a fall in dollars (loss_stop, the sleeve controllers); max_dd_pct is a percent
RATIO = set('pct pcts percent bp bps ratio share frac rate rates prob corr sharpe lev leverage hit lift mult scale factor gamma theta alpha beta score points pts pit pctile quantile irr brier skill chance trust stake vol kb mb gb'.split())
PRICE = set('price prices px'.split())
LEVEL = set('bid ask mid avg open high low close stop entry level limit tp sl hi lo vwap top bottom anchor arr mid0 mid1 bo bh bl bc ao ah al ac e1 e2 e3 t1 t2 t3 q5 q10 q25 q50 q75 q90 q95'.split())          # a price, or a sleeve's name ('bid'): only a number near the price is a price
SLEEVES = set('core swing lab harvest manual'.split())                                                                 # beside one of them, or in a box 'sl' (each sleeve's own), 'bid' is the range buy and not a price
FRAC = set('target targets exposure dial weight weights maker taker fm ft slip'.split())                                  # a part of the account: stays while it is not above 1, or a whole percent
OPEN_N = set('core_band min_buffer daycap_sell_x gone_reads tg_queue_max view_workers keep research_duty slice tool_rounds ask_max_tokens review_max_tokens sd_floor_rel'.split())          # settings whose names hold no word of the lists above and that are a share, a factor or a count
SET_END = set('s ms sec secs seconds min mins minutes h hours d days fills lots calls reads rounds n cnt count x k z pct bp bps'.split())          # the unit of a setting stands at the end of its name: 'state_gen_hold_min' is minutes, 'core_band_min_usd' is dollars
RULE_OPEN = set('key scope type default lo hi zero_off values risk deny off_means since expires interp he uncal valid settable no_direction'.split())          # the fields of a rule (policy.table) that are the same for every account: constants of the code
STAGES = set('stages timings cpu'.split())                                                                             # a box of durations: its names are the names of the steps
TIME = set('t ts time day days date hour hours minutes mins sec secs seconds ms s h age at since until month year week boot expires due dur wait'.split())
AMOUNT_N = set('day_start lo_left used_hi win_used_hi price_effect price_effect_usd'.split())                                                                     # whole names that hold a word of a time or a price and are amounts: the day's first value of an account, what is left of an order, what a window used, the dollars that the price moved on what is held
BARE_T = set('t ts time day date at since until month year week boot expires due'.split())                           # a moment, not a duration: a date, a time stamp, or a small number
T_CAP = dict(ms=1e11, minutes=1e7, mins=1e7, min=1e7, hours=1e6, hour=1e6, h=1e6, days=1e5)                           # the longest duration in each unit; anything else is seconds
LONG = set('days hours h s ms mins minutes sec secs seconds age at ts t since until n count cnt'.split())            # at the end of a name with a money word: how long, when or how many ('hold_h', 'loss_n')
COUNT = set('n count cnt seq version rank bars bar port pid code http status orders fills trades rejects rejected errors tries streak files rows checks boots runs sent placed line lines step steps done signals sells buys closed pass windows analogs paths jobs tests chases pages late caught'.split())
IDS = re.compile(r'(?i)^(account|account_?id|sub_?account|user_?id|oid|order_?id|exchange_?id|chat_?id|telegram_chat_id|telegram_token|heartbeat_url|api_?key|key|secret|token|passphrase|nonce|signature|ip|email|e_?mail|address|wallet)$')
# the files under state/, data/ and learn/ that are NOT an account's: market data, what was learned from it, and the paper accounts, which start from their own
# 1,000$. A name stands here only after its writer was read; every other file is an account's, also one that a later version adds. Fix round FIND (S2D-D6): files by
# their names, never a folder, so a new file beside them (data/factory/state.json held the owner's experiments in dollars) is an account's from its first day
STREAMS = ('dvol_1m', 'okx_funding', 'okx_putcall', 'kraken_funding', 'fear_greed', 'fred', 'etf_flows', 'coinmetrics', 'venue_shadow', 'ubtc_peg')          # forward.STREAMS (a test compares them)
PUBLIC = re.compile(r'''^(?:
    data/(?:hist/(?:btc\.sqlite(?:-wal|-shm|-journal)?|export/btcusd_(?:m|h|d|w|mo|y)\d{1,2}\.(?:csv|parquet))|(?:historical|updates|official)/btcusd_[a-z]+_1min_[\w-]+\.csv(?:\.part)?
        |collect/(?:(?:_seen/)?(?:oi_1min|oi_hist_binance|funding_[a-z]+|fred_[A-Z0-9]+|dvol|metrics_daily|fear_greed|onchain_now|cm_live|micro_1min|usd_ils|vision_klines_1m|cex_quotes_1m)\.csv(?:\.jsonl|\.keys\.json)?|_seen/_state\.json|etf_flows\.json|macro_extra\.json|cex_quotes_state\.json|options/\d{4}-\d\d-\d\d\.json)
        |pit/(?:\d{4}-\d\d-\d\d\.json|streams/(?:_status\.json|STREAM(?:\.jsonl|\.known\.json)))|raw/STREAM/\d{4}-\d\d/\d{4}-\d\d-\d\d_[0-9a-f]{24}
        |record/(?:bitstamp|binance|cex|liq)/\d{4}-\d\d-\d\d_(?:trades1s|book10s|liq)\.csv|record_agg/(?:_done\.json|(?:cex|bitstamp|binance)/(?:\d{4}-\d\d|daily)\.csv)|quarantine/\d{4}-\d\d\.jsonl
        |coins/(?:status\.json|[A-Z0-9]{5,20}_(?:1h|fund)\.csv)|eth/ethusd_5m\.csv|ranges/log(?:_t)?\.jsonl|bandpid/(?:log|scores)\.jsonl|horizons/bands\.jsonl|tfsim/latest\.json|steps/f2\.json|targets/plans\.jsonl|factory/(?:prereg|results)\.jsonl|forward/f4\.jsonl)
  | data/live_1min\.csv
  | learn/(?:oos\.pkl|latest\.json|forecasts\.csv)
  | state/(?:ledger|history)(?:_(?:v\d[a-z]*|s1|controls|controls_ledger))?\.csv
  | state/(?:history_all_\d{4}-\d\d-\d\d|baseline(?:_v\d[a-z]*)?|ledger_prep|ledger_stamps|onchain_check|onchain_used|funding_gate|walk_cache|v7lab|futuremap|gbm28|hist28|analog2|allhz|arena|multi|magnitude|obmodel|r13|path9|pf|regime
        |lab|eth|fill_audit|replay|superaudit|ideas|vaults|predictions_history|market_state|venuewatch|brain_shadow)\.json
  | state/(?:arena_plans|magnitude|market_state_log|news|regime|replay_check|replay_hash|research_log|trials|venue_health|venue_meta)\.jsonl
  | state/(?:predictions|mtf_log|magnitude_rv|pinned_funding|pinned_funding_rt|pinned_rate|gaps|heartbeat|engine_starts)\.csv
  | state/(?:lab/(?:registry\.json|hist\.json|live\.pkl)|swings/(?:live|hist)\.json|forecasts/swq(?:_model\.json|\.csv)|surprise/(?:log\.jsonl|alerts\.json)|analog/(?:[a-z0-9]+_(?:t|feat|out)\.npy|meta\.json|now\.json)
        |(?:candlex|learn28|measure)/(?:summary|grade|(?:m|h|d|w|mo|y)\d{1,2})\.json|replay_arena/state/arena(?:\.json|_plans\.jsonl)|minmove/\d{4}-\d\d\.jsonl)
)$'''.replace('STREAM', '(?:' + '|'.join(STREAMS) + ')'), re.X)
PACKED = re.compile(r'(?:\.(?:gz|tmp|bak|old|incompatible|[12]))+$')
# a real-money or margin account's own folders and what stands for them: they never go to the weekly copy, not even cleaned
ACCT_DIR = re.compile(r'^state/(?:live|live_[^/]+|margin[^/]*|forensic|twins)(?:[/.]|$)')
# the paper accounts by their exact names (they start from their own 1,000$), and the only places where they stand: {a view: the boxes that hold them, '' = the
# view itself, '!' at the end = the box is a paper account itself}. Inside a real account's box no name opens an exception
PAPER = re.compile(r'^(?:v7|v7s|v7v|v7n|v7q|v7z|v7ns|s1|v6c|v6|v5|v4|v3|d|pf)$')
PAPER_AT = {'state': ('', 'acc'), 'diagnostics': ('state',), 'perf': ('accounts',), 'scorecard': ('paper',), 'aibrain': ('paper!',)}
PAPER_SNAP = ('paper',)                                                                                                 # a line of the time machine
# the views whose handler reads no account at all: the market, the research and one paper account each. Every other view belongs to an account. A name stands here
# only after its handler was read, and a test calls it with a seeded account
VIEW_PUBLIC = re.compile(r'^(?:research|(?:api_)?(?:registry|swings|forecasts|allhz|ranges|horizons|steps|tfsim|timeframes|analog|magnitude|hist28|tm_info|verdicts|frozen|history_\d{4}-\d\d-\d\d|account_(?:v7|v7s|v7v|v7n|v7q|v7z|v7ns|s1|v6c|v6|v5|v4|v3|d)))$')
# the tools of the AI brain (engine.ai_tool) that read no account: the market, the research and the calculators. The answer of every other one is cleaned like
# an account's file before a cloud model reads it
TOOL_PUBLIC = set('rule_test level_chance plan_outcomes research events timeframes steps horizons pathwin tfsim ranges liqmap playbook family_split history_full measured candle_inside'.split())
ACCT_KEY = re.compile(r'^(live|real|account|accounts_live|spot_accounts|margin_accounts|live_state|forensic|holds|bal|balances|core|books|main|status)$')
ACCT_LINE = re.compile(r'(?:^|[\s\d])live(?:[\s_]|$)|כסף אמיתי|הצללה|margin|יתרה|שווי החשבון')
USD_T = re.compile(r'(?<![\w.,])([+-]?\d[\d,]*(?:\.\d+)?)(\s?)(\$|USD\b|דולר)|(\$\s?)([+-]?\d[\d,]*(?:\.\d+)?)')
BTC_T = re.compile(r'(?<![\w.,])([+-]?\d[\d,]*\.\d+)(\s?)(BTC\b|₿|ביטקוין)')
NUM_T = re.compile(r'(?<![\w.,:/-])[+-]?\d[\d,]*(?:\.\d+)?(?![\w%:/-]|\.\d)')
# an account's free text: what a number is (a date or an id's short name is skipped as a whole; a number with thousands commas is one number), and what
# stands next to it and says that it may stay
NUM_X = re.compile(r'''(?P<skip>\#[0-9a-f]{6}(?![0-9A-Za-z])
      | (?<!\d)(?:19|20)\d\d-[01]\d(?:-[0-3]\d)?(?:[T\ ,]{1,2}[0-2]?\d:[0-5]\d(?::[0-5]\d(?:\.\d+)?)?)?(?!\d)
      | (?<!\d)(?:19|20)\d\d[01]\d[0-3]\d(?:[T_-]?\d{4,6})?(?![\d.,]*\d)
      | (?<![\d:.,])[0-2]?\d:[0-5]\d(?::[0-5]\d(?:[.,]\d+)?)?(?![\d:])
      | (?<![\d.,])[0-3]?\d\.[01]?\d\.(?:20)?\d\d(?![\d.]) | (?<![\d.,])[0-3]\d\.[01]\d(?=\ \d\d:\d\d)
      | (?<![\d.,])\d{1,3}(?:\.\d{1,3}){2,}(?![\d.]))
    | (?P<num>(?:(?<![\w.,\u05be])[+\-\u2212])?(?:\d{1,3}(?:,\d{3})+(?!\d)|\d+)(?:\.\d+)?(?:[eE][+-]?\d{1,3}(?!\w))?)''', re.X)
CUR = {'btc', 'usd', 'usdt', 'usdc', 'eur', 'ils', 'gbp'}
CUR_R = re.compile(r'[\u200e\u200f]?\s?(?:[$\u20ac\u20aa\u20bf]|(?:USDT?|USDC|BTC|EUR|ILS|GBP|sats?|dollars?)\b|דולר|ביטקוין|שקל|יורו)', re.I)
CUR_L = re.compile(r'(?:[$\u20ac\u20aa\u20bf]|(?<![A-Za-z])(?:USDT?|USDC|BTC|EUR|ILS|GBP)\s*[=:]?)[\s\u200e\u200f]*$', re.I)
QQ = r'\\*["\u05f4\u2033\u201d]'; Q1 = r"['\u05f3\u2032\u2019]"                                                                    # the sign inside a Hebrew short word, however it was typed (S2D-D12)
PCT_R = re.compile(r'[\u200e\u200f]?\s?(?:[%\u2030]|(?:bps?|pct|pp)(?![A-Za-z])|נק' + QQ + 'ב|נ' + QQ + r'ב|נקודות|נקודה|אחוז)')
MEASURE = re.compile(r'\s?(?:(?:ms|s|secs?|seconds?|m|mins?|minutes?|h|hrs?|hours?|d|days?|weeks?|KB|MB|GB|TB|bytes)(?![A-Za-z])|x(?!\s*[\d$]|[A-Za-z])|(?:שני(?:ות|יה|ה)|דק(?:ות|ה|' + Q1 + r')|שע(?:ות|ה)|ש' + Q1 + r'|ימים|ימי|יום|הימים|השעות|הדקות|שבוע(?:ות)?|חודש(?:ים)?|שנ(?:ים|ה)|פעמים|מ' + QQ + r'ש)(?![א-ת]))')      # after a number: a time, a size, times
NOUN_R = re.compile(r'\s(?:(?:orders?|files?|rows?|lines?|steps?|fills?|trades?|positions?|neighbou?rs?|pieces?|bars?|candles?|checks?|views?|accounts?|pages?|tries|times|calls?|errors?|events?|lots|jobs?|tests?|windows?|points?|records?|items?|sources?|actions?|threads?|runs?|entries|missing|of|UTC)(?![A-Za-z])'
                    r'|(?:ה|ב|מ|ל)?(?:פקוד|מנות|חתיכ|שכנ|קריא|נרות|שורות|קבצים|קובצי|פוזיצי|החלט|מילויים|עצירות|השהי|מכירות|קניות|עסקאות|ניסיונ|בקשות|צעדים|הודעות|התראות|כללים|חבילות|רשומות|פעולות|סבבים|בדיקות|מבחנים|טווחים|הגדרות|גרסאות|מקרים|תכונות|הזדמנויות|שערים|חשבונות|מצבים|משפחות|כניסות|יציאות|משתנים|ציונים|רעיונות|שיטות|לקחים|דפים|תחזיות|שאלות|מתוך|קטעים|מסלולים|תצוגות|שגיאות|כשלים|זירות|מקורות))')      # after a whole number: what it counts
NOUN_L = re.compile(r'(?:(?<![A-Za-z])(?:line|step|try|attempt|code|http|port|pid|seq|version|page|errno|rule|stage|check|test|rank|bar|round|day|positions?|neighbou?rs?|days|trades|pieces)|(?<![א-ת])(?:ב|ל|מ|ה)?(?:שלב|צעד|ניסיון|מתוך|רמה|מנה|סבב|מבחן|שורה|דף|גרסה|מספר|מינוף|פי|פוזיציות|שכנים|ימים|עסקאות|חתיכות|מנות))[\s:#]*$', re.I)
OF_CUR = re.compile(r'\s?(?:/|מתוך|of|out of)\s?[$\u20ac\u20aa]?\d[\d,]*(?:\.\d+)?' + CUR_R.pattern, re.I)                                          # "27 of 130$": both are amounts
KV_L = re.compile(r'([A-Za-z_][\w.]*)\\*["\']?\s*[=:]\s*\\*["\']?\$?$')
PRICE_L = re.compile(r'(?:@|(?<![A-Za-z])(?:price|px|mid|bid|ask|limit|stop|tp|sl|entry|level|quote|high|low)(?![A-Za-z])|מחיר|שער|לימיט|סטופ|יעד|רמה|מדרגה|מעל|מתחת|כניסה|עצירה)[^\d\n]{0,14}$', re.I)
AT_L = re.compile(r'(?:^|[\s(])ב[-\u05be]?[\s$\u200e\u200f]*$')                                                        # "BTC ב-88,123.5$"
AMT_L = re.compile(r'(?<![A-Za-z])(?:equity|balance|total|cash|budget|deposit|withdrawal|profit|loss|worth|value|amount|spent|fees?|capital)(?![A-Za-z])|שווי|יתר[הת]|הון|סכום|תקציב|רווח|הפסד|הפקד|משיכ|עמל[הת]|כסף|מזומן|נשאר|תקר[הת]|גבול', re.I)
UNDER_L = re.compile(r'(?:מעל|מתחת|(?<![A-Za-z])(?:above|below|under|over)(?![A-Za-z]))[^\d\n]{0,14}$', re.I)                                  # a border of anything: of a price, or of the account's money
OWN_T = re.compile(r'חשבון|הון|תקציב|יתר[הת]|שווי|(?<![A-Za-z])(?:account|budget|balance|equity)(?![A-Za-z])', re.I)        # a sentence that names the account's money: a border in it is dollars, also when it is as large as a price (S2D-D12)
ID_T = re.compile(r'(?<![\w.#/-])[A-Za-z0-9][A-Za-z0-9_-]{6,}(?![\w/]|\.\w)')
REQ_ID = re.compile(r'(?=\d*[a-f])(?=[a-f]*\d)[0-9a-f]{12}')                                                                # the random id of a waiting request (engine.gov_request): one in twenty has too few digits to look like an id, or a piece that looks like a date
DATE_T = re.compile(r'(?:19|20)\d{2}-?(?:0\d|1[0-2])(?:-?[0-3]\d)?(?:[T_ -]?\d{4,6}(?!\d))?')
SUB_ID = re.compile(r'\bup\d{6,}\b')                                                                                   # how the exchange names an account
ESC_T = re.compile(r'\\u(05[0-9a-fA-F]{2}|20[0-9a-fA-F]{2})')                                                               # a Hebrew letter as a JSON text inside a text spells it
RAW_T = re.compile(r'[:=/\\@]|sk-|\d{6}|[A-Za-z0-9]{14}')                                                              # a text with none of these holds no key, token, id, address or folder (RULES, CID, SUB_ID)
# the columns of the tables the bot writes, beside the names kind() knows: a first line is a header only when most of it is known
COLS = set('cid oid id kind side sleeve note text src type tif status reason why ev acct account mode tag by name key label state source venue pair symbol what how flag action event result'.split())
JSON_T = re.compile(r'"((?:[^"\\]|\\.)*)"(\s*:)?|(?<![\w.])-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?')
LINK = re.compile(r'(?i)\b(?:https?://|www\.|t\.me/|tg://)\S+|\b[a-z0-9-]+(?:\.[a-z0-9-]+)*\.(?:com|org|net|io|me|co|ru|xyz|app|info|link|site|top|gg|ly)(?:/\S*)?\b')


def _num(s):
    try: return float(str(s).replace(',', ''))
    except Exception: return None


def _int(s):
    """the number a text spells: a whole one as int, so that 12 and 12.0 stay apart"""
    return int(s) if re.fullmatch(r'\s*[+-]?\d{1,18}\s*', str(s)) else _num(s)


def _digits(s): return len(re.sub(r'\D', '', str(s)).lstrip('0'))


@functools.lru_cache(maxsize=20000)
def kind(name):
    """what the name of a field says about its number: amount / ratio / price / level / frac / time / count, or '' when it says nothing"""
    p = [x for x in re.split(r'[^a-z0-9]+', re.sub(r'([a-z0-9])([A-Z])', r'\1_\2', str(name)).lower()) if x]; s = set(p)
    if not p: return ''
    if '_'.join(p) in AMOUNT_N: return 'amount'
    if re.search(r'(?:^|[^A-Za-z])[A-Z]{3,6}$', str(name)): return 'amount'         # the code of a coin: how much of it there is
    if s & RATIO: return 'amount' if p[-1] in UNIT else 'ratio'                  # share_usd is an amount, usd_share is not
    if s & PRICE: return 'price'
    if s & UNIT: return 'count' if p[-1] in ('n', 'count') else 'amount'
    if s & (LEVEL | MONEY): return ('count' if p[-1] in ('n', 'cnt', 'count') else 'time') if len(p) > 1 and p[-1] in LONG else 'amount' if s & MONEY else 'level'
    if s & FRAC: return 'frac'
    if s & TIME: return 'time'
    return 'count' if s & COUNT else ''


def can_be_time(name, a):
    """can this number be what a name of a time says? A time stamp, a date written as a number, a duration that is not longer than its unit allows, and under a
    name of a moment ('t', 'day', 'since') nothing else than a small number (a day's or a week's number, a t statistic)"""
    if 1.2e9 <= a <= 2.2e9 or 1.2e12 <= a <= 2.2e12 or 1.2e15 <= a <= 2.2e15: return True
    w = float(a).is_integer(); p = [x for x in re.split(r'[^a-z0-9]+', re.sub(r'([a-z0-9])([A-Z])', r'\1_\2', str(name)).lower()) if x]; u = next((x for x in reversed(p) if x in TIME), '')
    if w and (19000101 <= a <= 21001231 and 1 <= a // 100 % 100 <= 12 or 190001 <= a <= 210012 and 1 <= a % 100 <= 12): return True
    if u in BARE_T: return a < 1e5 if w else a < 100. and len(repr(float(a)).split('.')[-1]) <= 4
    return a <= T_CAP.get(u, 4e9)


def is_account(rel):
    """does the file belong to a real account? Every file under state/, data/ and learn/ does, unless PUBLIC names it"""
    r = re.sub(r'^(?:\./)+', '', str(rel).replace('\\', '/')); r = PACKED.sub('', r)
    return r.split('/')[0] in ('state', 'data', 'learn') and not PUBLIC.match(r)


def forward(text, prefix=PREFIX):
    """a headline or any other text from outside, on its way to Telegram: look-alike forms folded (NFKC), invisible, bidirectional and
    control characters gone, links gone, and marked as a machine text"""
    t = unicodedata.normalize('NFKC', str(text or ''))
    t = ''.join(c for c in t if unicodedata.category(c) not in ('Cf', 'Cc', 'Co', 'Cs', 'Cn') or c in '\n\t')
    t = LINK.sub('[קישור הוסר]', t); t = re.sub(r'[ \t]+', ' ', t).strip()
    return (prefix or '') + t


def way(rel):
    """what the weekly copy does with a file: 'leave' (keys, settings, an account's own folder, an account's file that is not a text), 'copy' (the market's
    recordings, and what is not a text and no account's), 'clean' (every other text)"""
    r = str(rel).replace('\\', '/'); b = PACKED.sub('', r.rsplit('/', 1)[-1])
    if r.split('/')[0] not in ('state', 'data', 'learn') or ACCT_DIR.match(r) or b in ('privacy_salt.txt', 'token.txt'): return 'leave'
    if re.match(r'data/(?:hist|historical|updates|official|record|record_agg|raw)/', r) and not is_account(r): return 'copy'
    if b.endswith(('.json', '.jsonl', '.csv', '.txt', '.log', '.flag', '.md')): return 'clean'
    return 'leave' if is_account(r) else 'copy'


SWEEP_X = re.compile(r'(?<![\d.])(?:\d{1,3}(?:,\d{3})+(?!\d)|\d+)(?:\.\d+)?(?:[eE][+-]?\d{1,3}(?!\w))?')
GLUE = re.compile(r'[A-Za-z_]')


def spelled(tok):
    """a number of a text in one spelling: no commas, no exponent, no zeros at its end"""
    t = tok.replace(',', '')
    if 'e' in t or 'E' in t:
        try: t = f'{float(t):.12f}'
        except (ValueError, OverflowError): return t
    return t.rstrip('0').rstrip('.') if '.' in t else t


SEP_R = re.compile(r'[\\/]+'); NAME_L = re.compile(r'[\w.-]'); NAME_R = re.compile(r'[\w-]|\.\w')


def _dirs(t): return PATHS.sub(lambda m: ''.join(x if DIR_OK.match(x) or not x.strip('\\/') else MASK for x in re.split(r'([\\/]+)', m.group(0))), t)


@functools.lru_cache(maxsize=8)
def _borders(paths):
    """{(the last letter of a folder's name, the first letter of the name inside it): [(the two names, is the second one the last)]} for the folders this bot knows by
    their full path (V0.11 second fix round FIND, S2D-D7): so a piece of such a path is known where a text was cut inside it. Only a folder whose names PATHS would mask"""
    D = {}
    for p in paths:
        p = str(p).rstrip('\\/').lower(); z = '\\' if '\\' in p else '/'; K = [x for x in SEP_R.split(p) if x]
        if _dirs(p + z + 'x') == p + z + 'x': continue
        for i, (x, y) in enumerate(zip(K, K[1:])):
            for k in ((x[-1], y[0]), ('*', y[0])): L = D.setdefault(k, []); q = (x, y, i + 2 == len(K)); L += [] if q in L else [q]          # '*': the name before it was masked by another rule
    return D


def _parts(name): return [x for x in re.split(r'[^a-z0-9]+', re.sub(r'([a-z0-9])([A-Z])', r'\1_\2', str(name)).lower()) if x]


def _head(t):
    """the columns of a table whose name says price: (their places, one cell with its separator, how many columns, the separator), or () when it has none"""
    a = t[:t.find('\n') + 1 or len(t)].rstrip('\r\n'); sep = max(',\t;|', key=lambda c: (a.count(c), c == ',')); h = next(csv.reader([a], delimiter=sep), [])
    at = {i for i, c in enumerate(h) if kind(c.strip()) == 'price'}; z = re.escape(sep)
    return (at, re.compile(rf'(?:"(?:[^"]|"")*"|[^"{z}])*(?:{z}|$)'), len(h), sep) if at and len(h) > 1 else ()


class Sweep:
    """the last step before anything leaves: the numbers the account rule masked in the account's own files and books (at least five significant digits) are
    masked wherever they still stand, in every printed form (0 to 8 decimals, rounded or cut, with commas, as an exponent). A safety net, and it says when
    it caught something: files = {file: hits}; a hit means that a rule missed a place, and the rule is what has to be mended.
    A number near today's price is looked for only with seven digits or more, or every price in the files would be a hit; so is any number in the recordings
    of the market (is_account() says no), where millions of numbers would meet a five-digit one by chance, and so is an old line of an account's tables
    (old: beyond the last RECENT numbers of a table). At most MOST numbers are looked for, the books and the newest of every table first; report() says how
    many were not. A column or a key whose name says price is not looked at while the number can be a price of Bitcoin (S2D-D13): on an account worth about one
    coin a price meets an amount by chance; what else was met near the price (a sentence, say) is counted as a possible chance"""
    MOST = 100000; RECENT = 1000

    def __init__(self, price=0.): self.price = float(price or 0.); self.short = set(); self.long = set(); self.files = {}; self.seen = set(); self.left = set(); self.later = []; self.chance = 0

    def add(self, vals, old=False):
        for v in vals:
            try: a = round(abs(float(v)), 10)
            except (TypeError, ValueError): continue
            if a in self.seen or not a or a >= 1e12 or 1.2e9 <= a <= 2.2e9: continue
            if len(self.seen) >= self.MOST: self.left.add(a); continue
            self.seen.add(a); near = old or self.price > 0 and .5 * self.price <= a <= 2. * self.price; f = f'{a:.9f}'; i = f.index('.')
            for d in range(10):                                                                                             # the last one: the number as it is stored, with every decimal it has (S2D-D9)
                for q in (f'{a:.{d}f}', f[:i + 1 + d]) if d < 9 else (spelled(repr(abs(float(v)))),):
                    q = q.rstrip('0').rstrip('.') if '.' in q else q; n = len(q.replace('.', '').lstrip('0'))
                    if n >= 7: self.long.add(q)
                    elif n >= 5 and not near: self.short.add(q)
        return self

    def old(self, vals):
        """the older numbers of a table, the newest first: they wait until every file was cleaned (text() asks for them), and then the newest of each table go first"""
        self.later.append(list(vals))

    def _late(self):
        L, self.later = self.later, []; i = 0
        while any(i < len(x) for x in L):
            for x in L: self.add(x[i:i + 500], old=True)
            i += 500

    def _hit(self, w, F):
        q = spelled(w)
        if any(q in f for f in F): return True
        return len(q.partition('.')[2]) > 8 and (lambda z: any(z in f for f in F))(spelled(f'{float(q):.8f}'))          # more decimals than are looked for: compared as rounded (S2D-D9)

    def _as_price(self, w):
        """can this number be a price of Bitcoin? (under a name that says price it is one)"""
        v = _num(w); return v is not None and (.1 * self.price <= abs(v) <= 10. * self.price if self.price > 0 else True)

    def text(self, rel, t, head=None):
        """the text without those numbers; what it finds is counted under rel"""
        if self.later: self._late()
        if not self.seen: return t
        tab = head if head is not None else _head(t) if PACKED.sub('', str(rel)).endswith('.csv') else ()
        if len(t) > 6e6:                                                                                                    # a big file part by part, so that its numbers are never all in memory
            out = []; i = 0
            while i < len(t): j = t.find('\n', i + 4000000) + 1 or len(t); out.append(self.text(rel, t[i:j], tab)); i = j
            return ''.join(out)
        r = str(rel); own = r.startswith('views/') or is_account(r) or r.split('/')[0] not in ('state', 'data', 'learn', 'record_sample'); F = (self.long, self.short) if own else (self.long,)
        bad = {w for w in set(SWEEP_X.findall(t)) if len(w) >= 5 and self._hit(w, F)}
        if not bad: return t
        n = [0]; key = ['']; js = PACKED.sub('', r).endswith(('.json', '.jsonl'))
        def num(m):
            a, b = m.span(); w = m.group(0)
            if w not in bad or '.' not in w and ',' not in w and (GLUE.match(m.string[a - 1:a]) or GLUE.match(m.string[b:b + 1])): return w          # digits inside a hash or a name
            n[0] += 1; self.chance += self.price > 0 and .5 * self.price <= (_num(w) or 0.) <= 2. * self.price; return MASK
        def free(k, w): return kind(k) == 'price' and '_'.join(_parts(k)) not in AMOUNT_N and self._as_price(w)
        def part(m):
            q = m.group(0)
            if m.group(2): key[0] = m.group(1)
            if q[0] == '"': return q if not m.group(2) and re.fullmatch(r'"[\d.,]+"', q) and free(key[0], q[1:-1]) else SWEEP_X.sub(num, q)
            if free(key[0], q): return q
            w = SWEEP_X.sub(num, q); return q if w == q else '"' + MASK + '"'
        def line(x):
            c = re.findall(tab[1], x) if any(w in bad for w in SWEEP_X.findall(x)) else []; c = c[:-1] if len(c) > 1 and not c[-1] and c[-2][-1:] != tab[3] else c
            return x if not c else SWEEP_X.sub(num, x) if len(c) != tab[2] else ''.join(y if i in tab[0] and self._as_price(y.strip('," \t;|\r')) else SWEEP_X.sub(num, y) for i, y in enumerate(c))
        t = JSON_T.sub(part, t) if js else '\n'.join(line(x) for x in t.split('\n')) if tab else SWEEP_X.sub(num, t)
        if n[0]: self.files[r] = self.files.get(r, 0) + n[0]
        return t

    def report(self):
        return dict(numbers=len(self.seen), numbers_not_looked_for=len(self.left), hits=sum(self.files.values()), hits_near_the_price=int(self.chance), files=dict(self.files))


def real_family(k):
    """a family of the loop whose values are the money of a real account ('real', 'real_<account>')"""
    return str(k) == 'real' or str(k).startswith('real_')


def index_of(L):
    """[[day, value, ...], ...] with every value as an index, the first one = 100 (S2D-D5)"""
    a = next((float(x[1]) for x in L if x[1]), 0.); return [[x[0], round(float(x[1]) / a * 100, 3) if a and x[1] is not None else None] + list(x[2:]) for x in L]


class Privacy:
    def __init__(self, home, known=None, amounts=None, price=None, on=None, salt_file=None, books=None, folders=None):
        """known() -> the secret strings and ids in memory; amounts() -> the balances of the real-money accounts now (dollars and BTC);
        price() -> the last price (a number near it is a price, not an amount); on() -> enforce.privacy is on; books() -> the accounts' own books as they stand in
        memory (what the last sweep of a single text looks for); folders() -> the full paths of other folders that the bot writes about (other installs, the copy's
        folder), beside its own, the user's and Python's"""
        self.books = books or (lambda: []); self.folders = folders or (lambda: [])
        self.home = str(home or ''); self.known = known or (lambda: []); self.amounts = amounts or (lambda: []); self.price = price or (lambda: None); self.on = on or (lambda: True)
        self.salt_file = salt_file or (os.path.join(self.home, 'state', 'privacy_salt.txt') if self.home else None); self._salt = None; self.n = dict(line=0, out=0, refused=0, swept=0)
        self._tl = threading.local(); self._net = (None, 0.)

    # ---------------------------------------------------------------- pieces
    def salt(self):
        """this install's own random value: an order id becomes the same #xxxxxx in every file of this computer, and cannot be tried back"""
        if self._salt: return self._salt
        try:
            v = open(self.salt_file, encoding='utf-8').read().strip()
            if len(v) >= 32: self._salt = v; return v
        except Exception: pass
        self._salt = secrets.token_hex(16)
        try:
            os.makedirs(os.path.dirname(self.salt_file), exist_ok=True)
            with open(self.salt_file, 'w', encoding='utf-8') as f: f.write(self._salt)
        except Exception: pass
        return self._salt

    def ref(self, s): return '#' + hashlib.sha256((self.salt() + '|' + str(s)).encode()).hexdigest()[:6]

    def secrets_(self, t):
        """keys, tokens, ids and personal folders: masked in every text, whatever its level or its kind"""
        c = self._ctx()
        for v in c['known']: t = t.replace(v, MASK)
        if not RAW_T.search(t): return t
        for rx, sub in RULES:
            if sub is None: t = rx.sub(lambda m: m.group(0) if m.group(3).lower() in _WORDS or m.group(3)[:1] in '{[(' else m.group(1) + m.group(2) + MASK, t)
            else: t = rx.sub(sub, t)
        t = SUB_ID.sub(lambda m: self.ref(m.group(0)), CID.sub(lambda m: self.ref(m.group(0)), t))
        if self.home and len(self.home) > 3:
            for h in {self.home, self.home.replace('/', '\\'), self.home.replace('\\', '\\\\'), self.home.replace('\\', '/')}: t = t.replace(h, '<bot>')
        if c['dirs']: t = self._shards(t, c['dirs'])
        return TAG_T.sub(r'\1src_\2', _dirs(t))

    @staticmethod
    def _shards(t, D):
        """a piece of a path that this bot knows, in a text that was cut inside it (the end of a trace, the first letters of a reason): the names of its folders go like in a
        whole path, also half a name. D: _borders()"""
        low = t.lower(); S = []
        if len(low) != len(t): low = t
        for m in SEP_R.finditer(t):
            s, e = m.span()
            for x, y, last in D.get((low[s - 1:s], low[e:e + 1]), ()):
                a = 0 if low[s - 3:s] == MASK else next((i for i in range(1, len(x)) if low[s - i - 1:s - i] != x[-i - 1]), len(x)); b = next((i for i in range(1, len(y)) if low[e + i:e + i + 1] != y[i]), len(y))
                if a and NAME_L.match(low[s - a - 1:s - a]) or NAME_R.match(low, e + b): continue          # the same letters at the border of two other names
                if a and not DIR_OK.match(x): S.append((s - a, s))
                if not last and not DIR_OK.match(y): S.append((e, e + b))
        o = []; i = 0
        for a, b in sorted(set(S)):
            if a >= i and t[a:b].strip('*'): o += [t[i:a], MASK]; i = b
        return ''.join(o) + t[i:]

    def cut(self, t, n, acct=False):
        """a text that leaves shortened to n letters (n < 0: its last ones): the whole of it is cleaned first and cut after that, so no half of a folder's name and no half of
        an amount is left at the cut (V0.11 second fix round FIND, S2D-D7). acct: by the rule of an account's text. Every place that shortens a text on its way out asks here"""
        t = str(t)
        if self.on():
            t = t[:n + 20000] if n >= 0 else t[n - 20000:]; t = self.account(t, 'text') if acct else self.line(t)          # (a very long text: what lies far beyond the cut is not read)
        return t[:n] if n >= 0 else t[n:]

    def _known_dirs(self):
        """the folders of _borders(): the bot's own, those the engine names, the user's, Python's and the one of temporary files"""
        try: more = [str(x) for x in self.folders() if x]
        except Exception: more = []
        own = os.path.expanduser('~').rstrip('\\/'); return _borders(tuple(dict.fromkeys([self.home, *more, own + ('\\' if '\\' in own else '/') + 'x', os.path.dirname(os.__file__), sys.prefix, sys.base_prefix, tempfile.gettempdir()])))

    def _ctx(self):
        """what one file is cleaned with: the secrets, the balances and the price are asked for once for the whole of it, not once for every text inside"""
        c = getattr(self._tl, 'c', None)
        if c is not None: return c
        try: kn = sorted({str(v) for v in self.known() if v is not None and len(str(v)) > 4 and str(v) not in ('False', 'None')}, key=len, reverse=True)
        except Exception: kn = []
        try: am = [x for x in (abs(float(x)) for x in self.amounts() if x is not None) if x > 0]
        except Exception: am = []
        try: px = float(self.price() or 0)
        except Exception: px = 0.
        return dict(known=kn, amts=am, price=px, text={}, dirs=self._known_dirs())

    def _one(self, f, *a):
        """f(*a) with one _ctx() for all of it"""
        if getattr(self._tl, 'c', None) is not None: return f(*a)
        self._tl.c = self._ctx()
        try: return f(*a)
        finally: self._tl.c = None

    def _amts(self): return self._ctx()['amts']

    def _is_price(self, v):
        p = self._ctx()['price']; return p > 0 and .5 * p <= abs(v) <= 2. * p

    def _gone(self, *v, key=''):
        """numbers that the account rule masked: the sweep looks for them in everything else. One that is as large as a price of today, and a whole one, are
        looked for only when the name of the field says that it is an amount: under any other name it may be the price itself or the number of an hour,
        which stand in every file"""
        g = getattr(self._tl, 'gone', None)
        if g is not None: g.extend(x for x in v if x and (kind(key) == 'amount' or not self._is_price(x) and not float(x).is_integer()))

    def balances(self, t, amts=None):
        """the balances of a real-money account now, wherever they stand in a text (a number shown to its own precision)"""
        amts = self._amts() if amts is None else amts
        if not amts: return t
        def hit(tok, near=False):
            v = _num(tok)
            if v is None or v == 0 or _digits(tok) < (5 if self._is_price(v) else 2 if near else 4): return False          # a number near the price is a balance only when five digits of it agree
            d = len(tok.split('.')[1]) if '.' in tok else 0
            return any(abs(abs(v) - a) <= .5 * 10 ** -d + 1e-9 * a for a in amts)
        t = USD_T.sub(lambda m: (MASK + m.group(2) + m.group(3) if hit(m.group(1), True) else m.group(0)) if m.group(1) else (m.group(4) + MASK if hit(m.group(5), True) else m.group(0)), t)
        return NUM_T.sub(lambda m: MASK if hit(m.group(0)) else m.group(0), t)

    def money_text(self, t):
        """every dollar and BTC amount of an account's text; a number near the price is a price and stays"""
        def usd(m):
            tok = m.group(1) or m.group(5); v = _num(tok)
            if v is None or self._is_price(v): return m.group(0)
            return MASK + m.group(2) + m.group(3) if m.group(1) else m.group(4) + MASK
        return BTC_T.sub(lambda m: MASK + m.group(2) + m.group(3), USD_T.sub(usd, t))

    # ---------------------------------------------------------------- what the callers use
    def line(self, t):
        """a log line, whatever its level"""
        t = str(t)
        if not self.on(): return t
        try: self.n['line'] += 1; return self._one(lambda: self.balances(self.secrets_(t)))
        except Exception: self.n['refused'] += 1; return REFUSED

    def walk(self, x, acct=False, key='', amts=None):
        """a JSON value: ids by their field's name, amounts inside an account's part, texts as texts"""
        if isinstance(x, dict):
            a = acct or x.get('mode') in ('live', 'shadow') and any(k in x for k in ('equity', 'bal', 'balances', 'core', 'orders'))
            o = {}
            for k, v in x.items():
                o[self._free(o, self.secrets_(k)) if isinstance(k, str) else k] = (MASK if isinstance(k, str) and IDS.match(k) and v not in (None, '', False, True) and not isinstance(v, (dict, list)) and not self._named(k, v)
                    else self.walk(v, a or (isinstance(k, str) and bool(ACCT_KEY.match(k)) and k in ('live', 'real', 'live_state', 'spot_accounts', 'margin_accounts', 'forensic')), str(k), amts))
            return o
        if isinstance(x, (list, tuple)): return [self.walk(v, acct, key, amts) for v in x]
        if isinstance(x, bool) or x is None: return x
        if isinstance(x, (int, float)):
            if acct and self.money_key(key): return MASK if x else x
            if amts and x and any(abs(abs(float(x)) - a) <= 1e-6 * a for a in amts) and _digits(repr(x)) >= (5 if self._is_price(x) else 4): return MASK
            return x
        t = self.secrets_(str(x))
        if acct and self.money_key(key) and _num(t) is not None: return MASK if _num(t) else t
        t = self.balances(t, amts)
        return self.money_text(t) if acct else t

    @staticmethod
    def _free(o, k):
        """a masked key that is already in the dictionary (two ids that are both ***) gets a number, so that no line of the file is lost"""
        n = 2; q = k
        while q in o: q = f'{k}~{n}'; n += 1
        return q

    @staticmethod
    def _named(k, v):
        """a field called key or token that holds a name of the program and not a credential ('gate.cash', 'v7ns')"""
        return str(k).lower() in ('key', 'account') and isinstance(v, str) and len(v) < 40 and not re.search(r'[0-9a-fA-F]{12,}|[A-Za-z0-9+/=_-]{24,}', v)

    @staticmethod
    def money_key(k): return kind(k) == 'amount'

    # ---------------------------------------------------------------- an account's file
    def _keep(self, key, x, money=False):
        """may this number of an account leave? (money: it stands inside a field that holds amounts)"""
        a = abs(x); k = kind(key)
        if not a or a != a or a == float('inf') or 1.2e9 <= a <= 2.2e9 or 1.2e12 <= a <= 2.2e12: return True                    # nothing, or a time stamp
        if k in ('ratio', 'price'): return True
        if k == 'time': return can_be_time(key, a)
        if k == 'amount': return False
        if k == 'count': return isinstance(x, int)
        if k == 'frac': return a <= 1. or a <= 100 and float(a).is_integer()
        return k == 'level' and self._near(a) or not money and isinstance(x, int) and a < 100

    def _near(self, a):
        p = self._ctx()['price']; return .1 * p <= a <= 10. * p if p > 0 else a >= 1000.

    def _ids(self, t):
        """the names that look like an id of an account or of an order (five digits or more in one word, dates and times aside) -> their short name"""
        def one(m):
            w = m.group(0)
            if REQ_ID.fullmatch(w): return self.ref(w)
            r = DATE_T.sub('', w); n = sum(c.isdigit() for c in r)
            if n < 5 or w.isdigit() and (1.2e9 <= int(w) <= 2.2e9 or 1.2e12 <= int(w) <= 2.2e12 or len(w) < 8): return w
            return self.ref(w)
        return ID_T.sub(one, t)

    def acct_text(self, t, amts=None):
        """free text of an account's file: ids, and every number but the ones whose neighbour says that they are a price, a percent, a ratio, a time, a date or a
        count"""
        t = str(t); c = self._ctx()['text']; k = c.get(t)
        if k is None:
            k = self._acct_text(t)
            if len(t) < 2000 and len(c) < 50000: c[t] = k
        self._gone(*k[1]); return k[0]

    def _acct_text(self, t):
        t = self._ids(self.secrets_(ESC_T.sub(lambda m: chr(int(m.group(1), 16)), t) if '\\u' in t else t)); gone = []; end = [0]
        def one(m):
            a, b = end[0], m.end(); end[0] = b
            if m.group('skip') is not None or self._num_ok(t, m.start(), b, m.group('num'), a): return m.group(0)
            v = _num(m.group('num').replace('\u2212', '-')); gone.append(abs(v or 0.)); return MASK
        return NUM_X.sub(one, t), gone

    def _num_ok(self, t, s, e, w, last=0):
        """does what stands next to this number of an account's sentence say that it may stay? t[s:e] is the number, last = where the number before it ended"""
        d = w.lstrip('+-\u2212'); v = abs(_num(d) or 0.); whole = d.isdigit() and v < 1e7; L = t[max(last, s - 48):s]; R = t[e:e + 16]; c = L[-1:]
        if not v or 1.2e9 <= v <= 2.2e9 or 1.2e12 <= v <= 2.2e12 or d == '1' and c == R[:1] == '\t': return True               # nothing, a time stamp, or a yes/no column (events.csv)
        if c == '#' or c == '_' or c.isascii() and c.isalpha():                                                             # a name with a digit in it (v7ns, R51), or a unit without a space (BTC0.5)
            g = re.search(r'[A-Za-z]*$', L).group(0).lower(); return g not in CUR and not CUR_R.match(R) and (whole and len(d) <= 4 or g == 'v' and len(d) <= 5)
        if PCT_R.match(R): return True
        x = int(d) if d.isdigit() else v; cur = CUR_R.match(R) or CUR_L.search(L); kv = KV_L.search(L)
        if kv:                                                                                                                # name=number: by the name, as in a field
            k = kind(kv.group(1)); ok = self._keep(kv.group(1), x) and not (cur and k not in ('price', 'level', 'ratio')); return ok and not (k in ('price', 'level', '') and self._bal(d, v))
        if self._is_price(v) and not self._bal(d, v):
            a = [m.start() for m in AMT_L.finditer(L)]; p = PRICE_L.search(L)                                                 # after a word of an amount only a word that says 'price' itself is believed ("the value above 90,000$" is no price)
            if p and UNDER_L.match(p.group(0)) and OWN_T.search(re.split(r'\n|[.!?](?=\s)', t[:s])[-1] + re.split(r'\n|[.!?](?=\s)', t[e:])[0]): return False
            if p and (not a or a[-1] < p.start() and re.match(r'(?i)@|price|px|מחיר|שער', p.group(0))) or not a and AT_L.search(L) and len(d.partition('.')[2]) <= 1: return True
        if cur or OF_CUR.match(t[e:e + 40]): return False
        if MEASURE.match(R): return True
        return whole and v < 1e6 and bool(NOUN_R.match(R) or v < 1e4 and NOUN_L.search(L) or v < 1e4 and (re.match(r'/\d{1,4}(?![\d.,/])', R) or re.search(r'(?<![\d.,/])\d{1,4}/$', t[max(0, s - 6):s])))

    def _bal(self, d, v):
        """is this number a balance of a real-money account now, to the digits it is printed with?"""
        am = self._ctx()['amts']
        if not am or _digits(d) < (5 if self._is_price(v) else 4): return False
        n = len(d.partition('.')[2]); return any(abs(v - a) <= .5 * 10 ** -n + 1e-9 * a for a in am)

    def acct_walk(self, x, key='', money=False, amts=None, paper=None):
        """a JSON value of an account's file. paper: where in it the boxes of the paper accounts stand (PAPER_AT), relative to x"""
        if isinstance(x, dict):
            here = paper and '' in paper; o = {}; own = key == 'sl' or not SLEEVES.isdisjoint(x); stop = 'dd' in x                                                                 # a loss stop's box: its limit is dollars beside the fall in dollars, not a price
            for k, v in x.items():
                n = str(k); box = isinstance(v, (dict, list, tuple)); q = None
                if paper and box:
                    if here and PAPER.match(n) or n + '!' in paper: o[n] = self.walk(v, False, n, amts); continue
                    q = [y[len(n) + 1:] for y in paper if y == n or y.startswith(n + '.')] or None
                if IDS.match(n) and v not in (None, '', False, True) and not box and not self._named(n, v): o[n] = MASK; continue
                if box and n in STAGES: o[n] = self.walk(v, False, n, amts); continue
                o[self._free(o, self._ids(self.secrets_(n)))] = self.acct_walk(v, 'core' if own and n == 'bid' else 'limit_usd' if stop and n == 'limit' else n, money or box and kind(n) == 'amount', amts, q)
            return o
        if isinstance(x, (list, tuple)):
            row = lambda v: isinstance(v, dict) and any(isinstance(v.get(k), str) and PAPER.match(v[k]) for k in ('key', 'k', 'name', 'acct_key'))
            return [self.walk(v, False, key, amts) if paper and '' in paper and row(v) else self.acct_walk(v, '' if isinstance(v, (list, tuple)) else key, money, amts) for v in x]          # a row inside a list ([[day, dollars, equity], ...]): the name of the list says nothing about its columns
        if isinstance(x, bool) or x is None: return x
        if isinstance(x, (int, float)):
            if self._keep(key, x, money): return x
            self._gone(abs(x), key=key); return MASK
        t = str(x)
        if not (REQ_ID.fullmatch(t) and key == 'id') and re.fullmatch(r'\s*[+-]?\d[\d,]*(?:\.\d+)?(?:[eE][+-]?\d+)?\s*', t) and _num(t) is not None:
            if self._keep(key, _int(t), money): return t
            self._gone(abs(_num(t)), key=key); return MASK
        return self.acct_text(t, amts)

    def _acct_csv(self, t, amts):
        """a table of an account's. Its separator comes from the file, its columns from a first line of known names; without such a line, or for a line that has
        more cells than columns (a sum with thousands commas and no quotes), every line is a text"""
        L = t.split('\n'); sep = max(',\t;|', key=lambda c: (L[0].count(c), c == ',')); h = [c.strip() for c in next(csv.reader([L[0].rstrip('\r')], delimiter=sep), [])]
        known = [c for c in h if c.lower() in COLS or kind(c)]
        if len(h) < 2 or len(known) < .6 * len(h) or not all(re.fullmatch(r'[A-Za-z_][\w .%/-]*', c or '_') for c in h): return '\n'.join(self.acct_text(x, amts) for x in L)
        o = io.StringIO(); w = csv.writer(o, lineterminator='\n', delimiter=sep)
        for i, q in enumerate(csv.reader(io.StringIO(t), delimiter=sep)):
            if not i: w.writerow([self._ids(self.secrets_(c)) for c in q]); continue
            if len(q) > len(h): w.writerow([self.acct_text(x, amts) for x in self.acct_text(sep.join(q), amts).split(sep)]); continue
            w.writerow([MASK if v and IDS.match(n) and not self._named(n, v) else self.acct_walk(v, n, False, amts) for v, n in zip(q, h)])
        return o.getvalue()

    def _cut(self, t, amts):
        """an account's JSON that does not parse (its last part only, or a line that was cut): number by number, each under the last name before it"""
        last = ['']
        def one(m):
            if m.group(1) is not None:
                if m.group(2): last[0] = 'core' if m.group(1) == 'bid' and (last[0] == 'sl' or last[0] in SLEEVES) else m.group(1); return '"' + self._ids(self.secrets_(m.group(1))) + '"' + m.group(2)
                v = self.acct_walk({last[0]: m.group(1)}, '', False, amts); return json.dumps(next(iter(v.values())), ensure_ascii=False)
            v = _int(m.group(0))
            if v is None or self._keep(last[0], v, True): return m.group(0)
            self._gone(abs(v), key=last[0]); return '"' + MASK + '"'
        return JSON_T.sub(one, t)

    def account(self, t, kind_='json', paper=None):
        """the whole text of an account's file (kind_: json / jsonl / csv / text)"""
        return self._one(self._account, str(t), kind_, paper)

    def _account(self, t, kind_, paper):
        amts = self._amts()
        try:
            self.n['out'] += 1
            if kind_ == 'json':
                try: return json.dumps(self.acct_walk(json.loads(t), '', False, amts, paper), ensure_ascii=False, indent=1 if '\n ' in t[:400] else None)
                except ValueError: return self._cut(t, amts)
            if kind_ == 'csv': return self._acct_csv(t, amts)
            L = []
            for x in t.split('\n'):
                if x.lstrip()[:1] in ('{', '[') and x.strip():
                    try: L.append(json.dumps(self.acct_walk(json.loads(x), '', False, amts, paper), ensure_ascii=False)); continue
                    except ValueError:
                        if kind_ == 'jsonl': L.append(self._cut(x, amts)); continue
                L.append(self.acct_text(x, amts))
            return '\n'.join(L)
        except Exception: self.n['refused'] += 1; return REFUSED

    def clean(self, x, name='x'):
        """a value of the engine's memory by the account rule, as a file of an account is"""
        return json.loads(self.account(json.dumps(x, ensure_ascii=False, default=str), 'json'))

    # ---------------------------------------------------------------- the last sweep
    def sweep(self):
        """a new sweep for one export or copy: what the accounts' books hold now. The files cleaned while it is open (collect) add theirs"""
        return Sweep(self._ctx()['price']).add(self._books())

    def _books(self):
        g = []
        for k in range(3):                                                                                                    # the accounts go on living while they are read
            try: b = json.loads(json.dumps(self.books(), ensure_ascii=False, default=str)); break
            except Exception: b = []
        old = getattr(self._tl, 'gone', None); self._tl.gone = g
        try: self._one(self.acct_walk, b)
        except Exception: pass
        finally: self._tl.gone = old
        return g + self._amts()

    def collect(self, sw, rel, t):
        """file(rel, t), and the numbers it masked in an account's own file go into the sweep (its folders, and the views that show its books)"""
        r = str(rel).replace('\\', '/'); own = ACCT_DIR.match(r) or re.match(r'views/(?:live|live_state|spot_accounts|margin_accounts|orders)\.json$', r)
        if not own: return self.file(rel, t)
        g = []; self._tl.gone = g
        try: return self.file(rel, t)
        finally:
            self._tl.gone = None; n = len(g) if PACKED.sub('', r).endswith('.json') else Sweep.RECENT          # a table or a log grows for years: its last numbers in every form, the older ones only by seven digits
            sw.add(g[::-1][:n]); sw.old(g[::-1][n:])

    def leave(self, rel, t, acct=True):
        """one text on its way out by itself (the diagnostics file, an answer of the AI supervisor's tools, what a cloud brain reads): cleaned, and swept with the
        numbers of the accounts' books, which are read again at most once a minute. acct False: a text that reads no account; None: only the sweep"""
        t = self.file(rel, t) if acct else t if acct is None else self.out(t); sw, at = self._net
        if sw is None or not 0 <= time.time() - at < 60.: sw = self.sweep(); self._net = (sw, time.time())
        q = Sweep(sw.price); q.seen, q.short, q.long = sw.seen, sw.short, sw.long; t = q.text(rel, t); self.n['swept'] += sum(q.files.values()); return t

    @staticmethod
    def setting(name, v, default=None, box=''):
        """may the value of a setting leave? The package's own may; so may one whose unit is a percent, a time, a count, a factor or basis points. A dollar or
        BTC value that the owner set may not, and a number whose name says nothing may not either (S2D-D14)"""
        if isinstance(v, bool) or v is None or v == default or not isinstance(v, (int, float)): return True
        p = _parts(name); q = p[-1] if p else ''; k = kind(name)
        if q in UNIT or '_'.join(p) in AMOUNT_N: return False
        return q in SET_END or k in ('ratio', 'time', 'count') or k == 'price' and q in SET_END or (k == 'frac' or box == 'caps') and abs(v) <= 1. or '_'.join(p) in OPEN_N

    def rules(self, t):
        """the page of the rules (/api/rules): what the code itself says about a rule stays as it is, and its value now by setting(); everything beside the
        rules, and a value now that is no number, by the account rule"""
        def go():
            x = json.loads(t); amts = self._amts()
            if not isinstance(x, dict) or not isinstance(x.get('rows'), list): return self.account(t, 'json')          # an error, or an answer of another shape
            def row(r):
                n = str(r.get('key') or '').split('.')
                return {k: v if k in RULE_OPEN or k == 'now' and isinstance(v, (int, float)) and self.setting(n[-1], v, r.get('default'), n[-2] if len(n) > 1 else '') else self.acct_walk(v, n[-1] if k == 'now' else k, False, amts) for k, v in r.items()}
            rows = [row(r) if isinstance(r, dict) else self.acct_walk(r, '', False, amts) for r in x.pop('rows')]; by = x.pop('by_scope', None); o = self.acct_walk(x, '', False, amts)
            return json.dumps(dict(o, by_scope=by, rows=rows), ensure_ascii=False, indent=1)
        try: self.n['out'] += 1; return self._one(go)
        except Exception: self.n['refused'] += 1; return REFUSED

    def settings(self, t, example=None):
        """config.json: the settings that are the package's own stay as they are, and so does one of a unit that says nothing about the account (setting()); an
        amount or an id that the owner set himself is masked. A text under a key that the example does not know is the owner's own words, so it is read like a note that he
        typed on a page (V0.11 second fix round FIND, S2D-D12)"""
        try: ex = json.load(open(example or os.path.join(self.home, 'config.example.json'), encoding='utf-8'))
        except Exception: ex = {}
        amts = self._amts()
        def go(a, b, k, box='', mine=False):
            if isinstance(a, dict): return {(n if isinstance(b, dict) and n in b else self._ids(self.secrets_(str(n)))): go(v, b.get(n) if isinstance(b, dict) else None, str(n), k, mine or not isinstance(b, dict) or n not in b) for n, v in a.items()}
            if a == b: return a
            if isinstance(a, str) and mine: return MASK if a and IDS.match(k) and not self._named(k, a) else self.acct_walk(a, k, False, amts)
            if isinstance(a, str): return MASK if a and IDS.match(k) and not self._named(k, a) else self.walk(a, False, k, amts) if kind(k) != 'amount' or _num(a) is None else MASK
            if isinstance(a, list): return [go(v, None, k, '', mine) for v in a]
            return MASK if a and isinstance(a, (int, float)) and not self.setting(k, a, b, box) else self.walk(a, False, k, amts)
        try: return json.dumps(go(json.loads(t), ex, ''), ensure_ascii=False, indent=1)
        except Exception: self.n['refused'] += 1; return REFUSED

    # ---------------------------------------------------------------- any other text
    def _csv(self, t, acct, amts=None):
        rd = list(csv.reader(io.StringIO(t)))
        if not rd: return t
        h = rd[0]; drop = [i for i, c in enumerate(h) if acct and self.money_key(c.strip())]; ids = [i for i, c in enumerate(h) if IDS.match(c.strip())]
        if not drop and not ids: return self.balances(self.secrets_(t), amts)
        o = io.StringIO(); w = csv.writer(o, lineterminator='\n'); w.writerow(h)
        for r in rd[1:]: w.writerow([MASK if (i in drop and (_num(v) or _num(v) is None and v)) or (i in ids and v and not self._named(h[i], v)) else v for i, v in enumerate(r)])
        return self.money_text(self.balances(self.secrets_(o.getvalue()), amts)) if acct else self.balances(self.secrets_(o.getvalue()), amts)

    def out(self, t, acct=False, kind=None, least=0):
        """a text that leaves the computer. A text it cannot scrub does not leave (a refusal line goes instead)"""
        return self._one(self._out, str(t), acct, kind, least)

    def _out(self, t, acct, kind, least):
        try:
            self.n['out'] += 1; amts = [a for a in self._amts() if not least or len(f'{a:.8f}'.replace('.', '').strip('0')) >= least]; s = t.lstrip()          # least: only a balance with so many digits is looked for
            if kind in (None, 'json') and s[:1] in '{[':
                try: return json.dumps(self.walk(json.loads(t), acct, '', amts), ensure_ascii=False, indent=1 if '\n ' in t[:400] else None)
                except ValueError: pass
            if kind == 'jsonl' or kind is None and s[:1] == '{':
                L = []
                for x in t.splitlines():
                    try: L.append(json.dumps(self.walk(json.loads(x), acct, '', amts), ensure_ascii=False))
                    except ValueError: L.append(self._text(x, acct, amts))
                return '\n'.join(L) + ('\n' if t.endswith('\n') else '')
            if kind == 'csv': return self._csv(t, acct, amts)
            return '\n'.join(self._text(x, acct, amts) for x in t.split('\n'))
        except Exception: self.n['refused'] += 1; return REFUSED

    def _text(self, x, acct, amts):
        x = self.balances(self.secrets_(x), amts); return self.money_text(x) if acct or ACCT_LINE.search(x) else x

    def file(self, rel, t):
        """one file or view of an export, or of the weekly copy: its path says whether it belongs to an account (everything does that no list names)"""
        r = str(rel).replace('\\', '/'); b = PACKED.sub('', r.rsplit('/', 1)[-1])
        if b == os.path.basename(self.salt_file or 'privacy_salt.txt') or b == 'token.txt': return MASK
        k = 'jsonl' if b.endswith('.jsonl') else 'csv' if b.endswith('.csv') else 'json' if b.endswith('.json') else 'text'
        if r == 'config.json': return self.settings(t)
        if PACKED.sub('', r) == 'state/loop.json': return self.loop(t)
        view = r.startswith('views/'); v = b.rsplit('.', 1)[0]; mixed = PAPER_AT.get(v[4:] if v.startswith('api_') else v) if view else PAPER_SNAP if r.startswith('state/snapshots/') else None          # the time machine's lines hold the paper accounts beside the real one
        if view and v in ('rules', 'api_rules'): return self.rules(t)
        if view and VIEW_PUBLIC.match(v): return self.out(t, kind=k)
        if not view and not is_account(r): return self.out(t, kind=k, least=6 if r.split('/')[0] in ('state', 'data', 'learn') else 0)      # a paper account's 1,000$ is not the owner's
        return self.account(t, k, paper=mixed)

    def loop(self, t):
        """the loop's state: the days of a real account are its money, so they leave as an index, the first day = 100 (S2D-D5); the rest by the account rule"""
        try: L = {k: index_of(v) for k, v in (json.loads(t).get('ledger') or {}).items() if real_family(k)}
        except Exception: L = None
        o = self.account(t, 'json')
        if not L: return o          # no ledger yet, or no real account in it
        o = json.loads(o); o['ledger'].update(L); return json.dumps(o, ensure_ascii=False)

    def pack(self, rel, b, sw=None):
        """the bytes of one file on their way to the weekly copy (way(rel) == 'clean'): cleaned like in an export; a packed text is opened, cleaned and packed
        again. sw: the copy's last sweep. None = it could not be cleaned, and stays on this computer"""
        r = str(rel).replace('\\', '/'); z = r.endswith('.gz')
        try: t = self.file(r, (gzip.decompress(b) if z else b).decode('utf-8')); t = sw.text(r, t) if sw is not None and t not in (REFUSED, MASK) else t
        except Exception: return None
        return None if t in (REFUSED, MASK) else gzip.compress(t.encode(), 6) if z else t.encode()

    @staticmethod
    def outname(rel):
        """the name of a file in what leaves the computer (S2D-D7)"""
        return TAG_T.sub(r'\1src_\2', str(rel))

    def report(self, t):
        """a report or an alert sent by Telegram: no secret, no id, no personal folder, no balance"""
        return self.line(t)
