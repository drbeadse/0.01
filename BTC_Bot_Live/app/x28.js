/* 9.9.24: the card every page of 9.9.23 now carries. One element in each page, <section id="x28card" data-x28="KIND">, and this
   script fills it from one saved view (/api/x28) according to what the page is for:
     overview  the stamp now, the error loop, the history store, the gates that cost most, the state of every part
     live      the a / c switch (one click, no phrase), the stamp of every sleeve, the last orders with their stamp, the lessons in
               force, the last gate codes, the measured targets
     ai        what the AI brain now reads from 9.9.24
     plan      gross / net / realizable of every frame, which extreme is expected first, the measured targets, the stamps
     orders    every recent order with its stamp, its lessons and the gates of the last day
     risk      the one cost function, the stamps with their robustness, the gate ledger
     errors    every lesson by the source it came from, the opportunity-to-execution gap, the gates, the 28 frames
     ready     the state of every part, the lessons waiting for a click, the ideas the gate ledger seeds, the snapshot
     frames    the store and its check, the 28 frames, what a candle did inside
     system    the store on disk, the jobs, the unified export, the words
   The card only reads; its one action is the mode switch on the real-account page, which posts with the page's token. */
(function () {
  function ready(f) { if (document.readyState !== 'loading') f(); else document.addEventListener('DOMContentLoaded', f); }
  function el(tag, cls, txt) { var e = document.createElement(tag); if (cls) e.className = cls; if (txt != null) e.textContent = txt; return e; }
  function num(x, d) { return x == null || x === '' || isNaN(x) ? '—' : Number(x).toLocaleString('en-US', { maximumFractionDigits: d == null ? 2 : d, minimumFractionDigits: 0 }); }
  function pct(x, d) { return x == null || isNaN(x) ? '—' : num(x, d == null ? 2 : d) + '%'; }
  function when(t) { if (!t) return '—'; var d = new Date(Number(t) * 1000); return isNaN(d) ? String(t) : d.toLocaleString('he-IL', { day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit' }); }
  function table(box, heads, rows, fill, emptyText) {
    var w = el('div', 'w'), t = el('table'), th = el('thead'), tr = el('tr'), tb = el('tbody');
    heads.forEach(function (h) { tr.appendChild(el('th', null, h)); }); th.appendChild(tr); t.appendChild(th); t.appendChild(tb); w.appendChild(t); box.appendChild(w);
    (rows || []).forEach(function (r) { var x = el('tr'); fill(r, function (v, cls) { var c = el('td', cls || null); if (v instanceof Node) c.appendChild(v); else c.textContent = v == null ? '—' : v; x.appendChild(c); return c; }); tb.appendChild(x); });
    if (!rows || !rows.length) { var e = el('tr'), c = el('td', 'm', emptyText || 'אין עדיין נתונים'); c.colSpan = heads.length; e.appendChild(c); tb.appendChild(e); }
    return t;
  }
  function h3(box, txt, href, linkTxt) { var h = el('h3', null, txt); if (href) { h.appendChild(document.createTextNode(' · ')); var a = el('a', null, linkTxt || 'לדף המלא'); a.href = href; a.style.fontWeight = '400'; a.style.fontSize = '12px'; h.appendChild(a); } box.appendChild(h); return h; }
  function note(box, txt, cls) { var d = el('div', 'm' + (cls ? ' ' + cls : ''), txt); box.appendChild(d); return d; }
  function pill(txt, cls) { return el('span', 'pill' + (cls ? ' ' + cls : ''), txt); }
  var GCLS = { A: 'up', B: 'up', C: 'warn', D: 'dn' }, SL = { core: 'ליבה', bid: 'קניית טווח', swing: 'תנודה', harvest: 'קציר טווח', lab: 'מעבדה', manual: 'ידני' };
  var SRC = { errors: 'מנוע הטעויות', gap: 'פער ביצוע ושערים', missed: 'פספוסים', loop: 'המעגל הסגור', measure: 'המדידה (אחוז שלא החזיק)', test: 'בדיקה אוטומטית שנכשלה', factory: 'מפעל היתרונות', opps: 'הזדמנויות', twin: 'תאום נייר (יעד נמדד)' };
  var EFF = { block_entry: 'חסימת כניסה', size_mult: 'מכפיל גודל', min_edge: 'רף יתרון נדרש', weight_mult: 'משקל בלוח', target: 'יעד נמדד', gate_relax: 'הרמת שער', report: 'דיווח' };

  /* ------------------------------------------------------------------ the blocks */
  var B = {};
  B.order = function (box, D) { note(box, 'הסדר המחייב בכל אחוז שמוצג כאן: ' + (D.order || []).join(' ← ') + '. אין אחוז יעד שנקבע מראש: כל אחוז הוא מה שנמדד.'); };
  B.stamp = function (box, D) {
    var S = D.stamp || {}; h3(box, 'חותמת אמון ומוכנות לכל מסלול (פקודה של 100$)', '/unified', 'כל הגדלים');
    if (S.on === false) return note(box, 'החותמת כבויה בהגדרות (stamp.on).');
    table(box, ['מסלול', 'נקרא בטווח', 'חותמת', 'ציון', 'מוכן', 'נטו נמדד', 'אחוז בר-מימוש', 'פגיעה', 't מול הרף', 'על מה זה נשען', 'מה חסר'], Object.keys(S.sleeves || {}), function (k, td) {
      var s = S.sleeves[k]; td(SL[k] || k); td(s.he || s.tf); td(pill(s.grade || 'D', GCLS[s.grade] || 'dn')); td(num(s.score, 0)); td(s.ready ? 'כן' : 'לא', s.ready ? 'ok' : 'm'); td(pct(s.edge_net, 3), s.edge_net > 0 ? 'ok' : s.edge_net < 0 ? 'bad' : '');
      td(s.p == null ? 'אין' : pct(s.p, 3)); td(pct(s.p_hit, 1)); td(s.t == null ? '—' : 't ' + (Math.abs(s.t) > 999 ? (s.t > 0 ? 'מעל 999' : 'מתחת ל-999-') : num(s.t, 2)) + ' · רף ' + num(s.t_req, 2)); td(s.basis, 'wrap'); td((s.why || []).slice(0, 3).join(' · ') || '—', 'wrap m');
    }, 'החותמת עוד לא חושבה');
    note(box, 'החותמת מתעדת ואינה חוסמת: היא מוצמדת לכל פקודה ונכנסת ליומן ההחלטות. חסימה היא רק דרך לקח.');
  };
  B.loop = function (box, D) {
    var L = D.lessons || {}; h3(box, 'מעגל הטעויות', '/lessons');
    if (L.on === false) return note(box, 'מעגל הטעויות כבוי בהגדרות (lessons.on): הבוט מתנהג כמו 9.9.23.');
    var c = L.counts || {}, g = el('div', 'row'); g.style.gap = '8px'; g.style.flexWrap = 'wrap';
    [[L.mode_he || ('מצב ' + (L.mode || 'c')), 'acc'], ['בתוקף: ' + (L.in_force || 0), L.in_force ? 'warn' : ''], ['מוכנים לקידום: ' + (c.ready || 0), c.ready ? 'up' : ''], ['בצל: ' + (c.shadow || 0), ''], ['הוצעו: ' + (c.proposed || 0), ''],
     ['חזרות על טעות שיש לה לקח בתוקף: ' + (L.repeats || 0), L.repeats ? 'dn' : 'up'], ['נרות שנחסמו בגלל לקחים: ' + pct((L.block_share || 0) * 100, 1), (L.block_share || 0) > .5 ? 'dn' : '']].forEach(function (x) { g.appendChild(pill(x[0], x[1])); });
    box.appendChild(g);
    var P = L.plan || {};
    note(box, P.enforce ? 'בתוכנית של החשבונות עכשיו: ' + ((P.blocks || []).length + ' חסימות כניסה, ') + (Object.keys(P.size || {}).length + ' מכפילי גודל, ') + ((P.relax || []).length + ' שערים מורמים') + (L.override ? ' · עקיפה ידנית פעילה' : '')
      : 'שום לקח לא חל עכשיו על כסף אמיתי: החשבון מתנהג כמו 9.9.23. לקח מקודם רק בלחיצה שלך.');
    (L.alerts || []).forEach(function (a) { note(box, '⚠ ' + (a.text || ''), 'warn'); });
  };
  B.inforce = function (box, D) {
    var L = D.lessons || {}; if (L.on === false) return; var rows = (L.list || []).filter(function (x) { return x.status === 'active' || x.status === 'promoted' || x.status === 'ready'; });
    h3(box, 'לקחים בתוקף ולקחים שמחכים ללחיצה', '/lessons');
    table(box, ['לקח', 'מצב', 'מה הוא עושה', 'מסלול', 'המקור', 'מה נמצא', 'חזרות'], rows, function (x, td) { td(x.id); td((L.status_he || {})[x.status] || x.status, x.status === 'ready' ? 'ok' : 'warn'); td((EFF[x.effect] || x.effect) + (x.value != null && typeof x.value !== 'object' ? ' ' + x.value : '')); td(SL[x.sleeve] || x.sleeve || 'הכול'); td(SRC[x.src] || x.src); td(x.text, 'wrap'); td(x.repeat || 0, x.repeat ? 'bad' : ''); }, 'אין לקח בתוקף ואין לקח שמחכה לקידום');
  };
  B.bysrc = function (box, D) {
    var L = D.lessons || {}; h3(box, 'כל טעות והחמצה, והלקח שנוצר ממנה', '/lessons', 'מעגל הטעויות');
    if (L.on === false) return note(box, 'מעגל הטעויות כבוי בהגדרות.');
    var by = {}; (L.list || []).forEach(function (x) { (by[x.src] = by[x.src] || []).push(x); });
    var rows = []; Object.keys(SRC).forEach(function (s) { (by[s] || []).forEach(function (x) { rows.push(x); }); if (!by[s]) rows.push({ src: s, none: 1 }); });
    table(box, ['המקור', 'לקח', 'סוג', 'מה הוא עושה', 'מצב', 'ראיות (n, t)', 'מה נמצא', 'חזרות'], rows, function (x, td) {
      td(SRC[x.src] || x.src); if (x.none) { var c = td('עוד לא נוצר לקח מהמקור הזה', 'm'); c.colSpan = 7; return; }
      td(x.id); td(x.kind === 'tighten' ? 'מהדק' : x.kind === 'expand' ? 'מרחיב' : 'לקריאה'); td((EFF[x.effect] || x.effect)); td((L.status_he || {})[x.status] || x.status); td((x.n == null ? '—' : x.n) + ', ' + (x.t == null ? '—' : num(x.t, 2))); td(x.text, 'wrap'); td(x.repeat || 0, x.repeat ? 'bad' : '');
    });
    note(box, 'כל מקור נקרא פעם ביום. לקח שעבר את רף הראיות רץ בצל; טעות שחוזרת אחרי שהלקח שלה בתוקף נספרת בעמודה "חזרות" ושולחת התראה.');
  };
  B.hist = function (box, D) {
    var H = (D.parts || {}).hist || {}; h3(box, 'היסטוריה מלאה: כל הדקות, 28 טווחים', '/hist28');
    if (H.on === false) return note(box, 'המאגר המלא כבוי בהגדרות (hist28.on).');
    if (H.never) return note(box, 'המאגר המלא עוד לא נבנה. הוא נבנה לבד בדקות הראשונות אחרי ההפעלה, מקובצי הדקות שהבוט כבר שומר.');
    var g = el('div', 'row'); g.style.gap = '8px'; g.style.flexWrap = 'wrap';
    [[num(H.minutes, 0) + ' דקות', ''], [num(H.days, 0) + ' ימים', ''], ['עד ' + (H.last || '—'), ''], [(H.frames || 28) + ' טווחים נגזרים', ''], [num(H.file_mb, 0) + ' MB בדיסק', ''], [H.verify === true ? 'הבדיקה השבועית עברה' : H.verify === false ? 'הבדיקה מצאה בעיה' : 'עוד לא נבדק', H.verify === true ? 'up' : H.verify === false ? 'dn' : 'warn'],
     ['עודכן לפני ' + (H.age_min == null ? '—' : num(H.age_min, 0)) + ' דק׳', H.age_min > 180 ? 'warn' : '']].forEach(function (x) { g.appendChild(pill(x[0], x[1])); });
    box.appendChild(g); note(box, 'הדקות נשמרות פעם אחת; שאר 27 הטווחים נגזרים מהן בלי עיגול ובלי ממוצע. המאגר לא נכנס לגיבוי: הוא נבנה מחדש מהקבצים.');
  };
  B.frames = function (box, D, opt) {
    opt = opt || {}; var F = (D.frames || []).filter(function (f) { return !opt.alive || f.real != null || f.learn === 'חי' || f.learn === 'מעניין'; });
    h3(box, opt.alive ? 'הטווחים שיש בהם משהו: אחוז בר-מימוש או תחזית שעברה' : 'ברוטו, נטו ובר-מימוש בכל 28 הטווחים (פקודה של 100$)', '/measure', 'אחוז נמדד');
    if (!(D.parts || {}).measure || (D.parts.measure || {}).never) note(box, 'המדידה עוד לא רצה: היא רצה פעם ביום אחרי שהמאגר המלא נבנה.');
    table(box, ['טווח', '1. ברוטו: עלייה חציונית מהפתיחה', '2. עלות הלוך ושוב', 'נטו חציוני', '3. אחוז בר-מימוש', 'פגיעה', 'איך', 'הלומד: מה צפוי ראשון', 'סיכוי עלייה', 'הלומד: פסיקה', 'למה אין'], F, function (f, td) {
      var a = el('a', null, f.he); a.href = '/candlex?tf=' + f.safe; td(a); td(pct(f.gross, 3)); td(pct(f.cost, 3)); td(pct(f.net, 3), f.net > 0 ? 'ok' : f.net < 0 ? 'bad' : ''); td(f.real == null ? 'אין' : pct(f.real, 3), f.real == null ? 'm' : 'ok');
      td(pct(f.hit, 1)); td(f.kind === 'pull' ? 'כניסה בנסיגה' : f.kind === 'rolling' ? 'חלונות מתגלגלים' : f.kind === 'open' ? 'כניסה בפתיחה' : '—'); td(f.first || '—'); td(f.p_up == null ? '—' : pct(f.p_up * (f.p_up <= 1 ? 100 : 1), 1)); td(f.learn || f.sample || '—', f.learn === 'חי' ? 'ok' : 'm'); td(f.real == null ? (f.why || '—') : '', 'wrap m');
    }, opt.alive ? 'באף טווח אין כרגע אחוז בר-מימוש או תחזית שעברה את הרף. זו תשובה חוקית: הבוט לא ממציא יעד.' : 'אין עדיין מדידה');
    if (!opt.alive) note(box, '"אין" בעמודת בר-מימוש אומר שאחרי עמלה והחלקה שום אחוז לא עבר את רף הראיות בטווח הזה. בטווחים של שנתיים ומעלה יש נרות בודדים בלבד, ואין מהם סטטיסטיקה תקפה.');
  };
  B.targets = function (box, D) {
    var T = D.targets || {}, lv = T.levels || {}, rl = T.real || {}; h3(box, 'יעדים נמדדים לצד היעדים הקבועים', '/measure');
    table(box, ['מסלול', 'היעד הנמדד', 'עצירה נמדדת', 'זמן החזקה', 'טווח', 'פסיקה', 'איפה הוא רץ'], ['swing', 'harvest'], function (k, td) {
      var x = lv[k]; td(SL[k]); if (!x) { var c = td('אין יעד נמדד: רק הכלל הקבוע רץ', 'm'); c.colSpan = 6; return; }
      td(pct(x.p * 100, 3)); td(x.bear == null ? '—' : pct(x.bear * 100, 3)); td(num(x.days, 1) + ' ימים'); td(x.tf); td(x.verdict, x.alive ? 'ok' : 'warn'); td(rl[k] && x.alive ? 'כסף אמיתי (קידמת את הלקח)' : 'תאום נייר בלבד, נמדד מול הקבוע', rl[k] && x.alive ? 'warn' : 'm');
    });
    note(box, 'יעד נמדד מגיע לכסף אמיתי רק כשההצעה חיה וגם קידמת את הלקח שלו בלחיצה. עד אז הוא רץ כתאום על הנייר, והתוצאה שלו מול היעד הקבוע מזינה את מעגל הטעויות.');
  };
  B.gates = function (box, D, opt) {
    var G = D.gap || {}; opt = opt || {}; h3(box, 'פנקס השערים: כמה כל שער חסך וכמה החמיץ', '/gap', 'פער ביצוע');
    if (!G.ok) return note(box, G.why || 'דוח הפער עוד לא נבנה (רץ פעם ביום).');
    table(box, ['שער', 'קוד', 'חסימות', 'הוחמץ $', 'נחסך $', 'שווי השער $', 't'], G.ledger || [], function (r, td) { td(r.he || r.code, 'wrap'); td(r.code, 'm'); td(num(r.blocks != null ? r.blocks : r.n, 0)); td(num(r.missed_usd, 2), 'bad'); td(num(r.saved_usd, 2), 'ok'); var v = r.net_usd != null ? r.net_usd : r.value_usd; td(num(v, 2), v > 0 ? 'ok' : v < 0 ? 'bad' : ''); td(num(r.t, 2)); }, 'אף שער לא עצר פקודה בתקופת הדוח (' + (G.days || 30) + ' ימים)');
    if (opt.last !== false) {
      h3(box, 'קודי השערים של 24 השעות האחרונות (' + (G.blocks_24h || 0) + ')');
      table(box, ['מתי', 'חשבון', 'קוד', 'השער', 'מסלול', 'רצה $', 'קיבל $'], G.last_blocks || [], function (r, td) { td(when(r.t)); td(r.acct); td(r.code, 'm'); td(r.he || '—', 'wrap'); td(SL[r.sleeve] || r.sleeve || '—'); td(num(r.want_usd, 2)); td(num(r.got_usd, 2)); }, 'אף שער לא עצר ולא הקטין פקודה ביממה האחרונה');
    }
    note(box, G.ledger_note || '');
  };
  B.gap = function (box, D) {
    var G = D.gap || {}; h3(box, 'פער בין הזדמנות לביצוע', '/gap');
    if (!G.ok) return note(box, G.why || 'דוח הפער עוד לא נבנה.');
    (G.headline || []).forEach(function (t) { note(box, t); });
    var st = G.by_stage || {};
    table(box, ['היכן אבדה ההזדמנות', 'כמה', 'אבד $ (פקודה של 100$)'], Object.keys(st), function (k, td) { td(st[k].he || k); td(num(st[k].n, 0)); td(num(st[k].lost_usd, 2), st[k].lost_usd > 0 ? 'bad' : ''); });
    var bc = G.by_class || {}, nm = { net: 'כל עלייה שהנטו שלה חיובי', '5-10': 'עליות של 5% עד 10%', '10+': 'עליות מעל 10%' };
    table(box, ['גודל המהלך', 'הזדמנויות', 'נתפסו', 'סך הנטו שהיה שם %'], Object.keys(bc), function (k, td) { td(nm[k] || k); td(num(bc[k].n, 0)); td(num(bc[k].captured, 0)); td(pct(bc[k].net_pct_sum, 1)); });
    note(box, 'עלות הלוך ושוב בדוח: ' + pct(G.round_trip_pct, 3) + '. הזדמנות נמדדת בדיעבד והיא גבול עליון: אף שיטה לא תופסת את כולה.');
  };
  B.costs = function (box, D) {
    var C = D.costs || {}; h3(box, 'העלות האחת שכל החלקים החדשים משתמשים בה', '/measure');
    if (!C.table) return note(box, 'העלות עוד לא חושבה (מחושבת עם המדידה היומית). ברירת המחדל: 0.25% בכניסה ועוד 0.25% ביציאה.');
    table(box, ['גודל פקודה $', 'עמלת כניסה', 'עמלת יציאה', 'החלקה לצד', 'הלוך ושוב, יציאה בלימיט', 'הלוך ושוב, יציאה בשוק', 'ב-$', 'ההחלקה'], C.table, function (r, td) { td(num(r.usd, 0)); td(pct(r.fee_in_pct, 3)); td(pct(r.fee_out_pct, 3)); td(pct(r.slip_side_pct, 3)); td(pct(r.limit_exit_pct, 3)); td(pct(r.market_exit_pct, 3)); td(num(r.cost_usd_limit_exit, 3)); td(r.assumed ? 'מונחת' : 'נמדדה', r.assumed ? 'warn' : 'ok'); });
    note(box, 'עמלה: ' + (C.fee_src || '—') + ' · החלקה: ' + (C.slip_src || '—') + '. קבועי העלות הישנים של המחקרים הרשומים מראש לא שונו; ההשוואה ביניהם ובין העלות הזו בדף "אחוז נמדד".');
  };
  B.orders = function (box, D) {
    var O = D.orders || {}; h3(box, 'הפקודות האחרונות של החשבונות האמיתיים, עם החותמת והלקחים של כל אחת', '/unified', 'בדיקת השלמות');
    table(box, ['מתי', 'חשבון', 'צד', 'מסלול', '$', 'מצב', 'חותמת', 'ציון', 'נטו נמדד', 'טווח', 'לקחים שחלו'], O.rows || [], function (r, td) {
      var s = r.stamp || {}; td(when(r.placed)); td(r.acct); td(r.side === 'buy' ? 'קנייה' : r.side === 'sell' ? 'מכירה' : r.side || '—'); td(SL[r.sleeve] || r.sleeve || '—'); td(num(r.usd, 2)); td(r.status || '—');
      td(r.stamp ? pill(s.grade || 'D', GCLS[s.grade] || 'dn') : 'בלי', r.stamp ? '' : 'm'); td(r.stamp ? num(s.score, 0) : '—'); td(r.stamp ? pct(s.edge_net, 3) : '—'); td(s.tf || '—'); td((r.lessons || []).join(', ') || '—');
    }, 'עוד לא נשלחה פקודה בחשבון אמיתי');
    note(box, (O.stamped || 0) + ' מתוך ' + (O.n || 0) + ' הפקודות השמורות נושאות חותמת. פקודה שנשלחה לפני שהחותמת נוספה היא בלי חותמת, והסיבה כתובה בתמונת המערכת.');
  };
  B.mode = function (box, D) {
    var L = D.lessons || {}; h3(box, 'איך לקחים מגיעים לכסף אמיתי: בחירה בלחיצה', '/lessons');
    if (L.on === false) return note(box, 'מעגל הטעויות כבוי בהגדרות.');
    var r = el('div', 'row'), msg = el('span', 'm'); r.style.gap = '8px'; r.style.flexWrap = 'wrap';
    [['c', 'מצב c: כל לקח רץ קודם בצל (ברירת המחדל)'], ['a', 'מצב a: לקח מהדק חל מיד, לקח מרחיב רץ קודם בצל']].forEach(function (m) {
      var b = el('button', L.mode === m[0] ? 'on' : null, m[1]); b.onclick = function () {
        var tk = document.querySelector('meta[name=bot-token]'); b.disabled = true; msg.textContent = 'שולח…';
        fetch('/api/lessons/mode', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-Bot-Token': tk ? tk.content : '' }, body: JSON.stringify({ mode: m[0] }) }).then(function (x) { return x.json(); })
          .then(function (j) { msg.textContent = j.ok ? 'נבחר מצב ' + j.mode + '. נכנס לתוכנית ' + (j.applies || 'בנר הבא') : (j.error || 'לא בוצע'); if (j.ok) setTimeout(load, 600); else b.disabled = false; }).catch(function () { msg.textContent = 'הבוט לא ענה'; b.disabled = false; });
      }; r.appendChild(b);
    });
    r.appendChild(msg); box.appendChild(r);
    note(box, 'בלי משפט אישור: לחיצה אחת. לקח לא נוגע במכירות וביציאות ולא עוצר את הבוט; כל לקח אפשר לכבות בלחיצה, ויש כפתור עקיפה. קידום של לקח מרחיב הוא תמיד בלחיצה נפרדת בדף "מעגל הטעויות".');
  };
  B.parts = function (box, D) {
    var P = D.parts || {}, J = D.jobs || {}; h3(box, 'מצב חלקי המדידה, הלקחים והחותמת', '/unified', 'תמונת מערכת');
    var rows = [['היסטוריה מלאה (28 טווחים)', P.hist, '/hist28', function (p) { return p.never ? 'עוד לא נבנה' : num(p.minutes, 0) + ' דקות, עד ' + (p.last || '—'); }], ['אחוז נמדד: ברוטו, נטו, בר-מימוש', P.measure, '/measure', function (p) { return p.never ? 'עוד לא רץ' : (p.alive || []).length + ' טווחים עם אחוז בר-מימוש מתוך ' + (p.frames || 28); }],
      ['הלומד על 28 הטווחים', P.learn28, '/measure', function (p) { return p.never ? 'עוד לא רץ' : (p.alive || []).length + ' טווחים שהתחזית שלהם עברה את הרף'; }], ['מבנה נר', P.candlex, '/candlex', function (p) { return p.never ? 'הסטטיסטיקה השבועית עוד לא רצה' : 'סטטיסטיקה ל-' + p.frames + ' טווחים'; }],
      ['פער ביצוע ופנקס שערים', P.gap, '/gap', function (p) { return p.never ? 'עוד לא נבנה' : (p.n || 0) + ' הזדמנויות, נתפסו ' + pct(p.capture_pct, 1) + ' · ' + (p.gates || 0) + ' קודי שערים'; }],
      ['מעגל הטעויות', P.lessons, '/lessons', function (p) { return p.on === false ? 'כבוי' : (p.mode_he || '') + ' · ' + (p.n || 0) + ' לקחים, ' + (p.in_force || 0) + ' בתוקף, ' + (p.repeats || 0) + ' חזרות'; }],
      ['חותמת', P.stamp, '/unified', function (p) { return p.on === false ? 'כבויה' : 'הטובה ביותר עכשיו: ' + (p.best || 'D') + ' · מסלולים מוכנים: ' + (p.ready || 0); }], ['תמונת מערכת מאוחדת', P.unified, '/unified', function (p) { return p.never ? 'עוד לא נבנתה' : (p.headline || ''); }]];
    table(box, ['חלק', 'מצב', 'פרטים', 'עודכן'], rows, function (r, td) { var p = r[1] || {}, a = el('a', null, r[0]); a.href = r[2]; td(a); var bad = p.ok === false, off = p.on === false; td(off ? 'כבוי בהגדרה' : p.never ? 'מתחיל' : bad ? 'אזהרה' : 'עובד', off ? 'm' : p.never ? 'warn' : bad ? 'bad' : 'ok'); td(r[3](p), 'wrap'); td(typeof p.at === 'number' ? when(p.at) : (p.at || (p.cycled ? when(p.cycled) : '—'))); });
    var jr = Object.keys(J); if (jr.length) table(box, ['עבודה', 'רצה לאחרונה', 'משך', 'ריצות', 'שגיאה'], jr, function (k, td) { var j = J[k]; td(j.label || k); td(j.last_ok || 'עוד לא'); td(j.last_s == null ? '—' : num(j.last_s, 1) + ' שנ׳'); td(j.runs || 0); td(j.error || '—', j.error ? 'bad wrap' : 'wrap'); });
  };
  B.ready = function (box, D) {
    var L = D.lessons || {}, G = D.gap || {}; h3(box, 'מה מחכה להחלטה שלך, ומה פנקס השערים זורע לבדיקה', '/lessons');
    var rd = (L.list || []).filter(function (x) { return x.status === 'ready'; }), seeds = (L.list || []).filter(function (x) { return x.src === 'gap' && (x.status === 'proposed' || x.status === 'shadow' || x.status === 'advice'); });
    table(box, ['לקח', 'מה הוא יעשה', 'מסלול', 'ראיות (n, t)', 'מה נמצא'], rd, function (x, td) { td(x.id); td(EFF[x.effect] || x.effect); td(SL[x.sleeve] || x.sleeve || 'הכול'); td((x.n == null ? '—' : x.n) + ', ' + (x.t == null ? '—' : num(x.t, 2))); td(x.text, 'wrap'); }, 'אין כרגע לקח שעבר את תקופת הצל ומחכה לקידום');
    table(box, ['רעיון מפנקס השערים', 'קוד השער', 'מצב', 'מה נמצא'], seeds, function (x, td) { td(x.id); td(x.code || '—', 'm'); td((L.status_he || {})[x.status] || x.status); td(x.text, 'wrap'); }, G.ok ? 'פנקס השערים לא מצא שער שעלה יותר ממה שחסך' : 'דוח הפער עוד לא נבנה');
    note(box, 'הבדיקות של המדידה, הלקחים והחותמת בדף המוכנות הן למידע בלבד: הן לא משנות את ההחלטה "מוכן" של המערכת הקיימת.');
  };
  B.unified = function (box, D) {
    var U = (D.parts || {}).unified || {}; h3(box, 'תמונת מערכת מאוחדת (Unified System Snapshot)', '/unified');
    note(box, U.never ? 'התמונה עוד לא נבנתה: היא נבנית פעם ביום, או בלחיצה בדף "תמונת מערכת".' : (U.at || '') + ' · ' + (U.headline || ''), U.never ? '' : U.ok ? 'ok' : 'warn');
    var a = el('a', 'btn', 'הורד את התמונה המאוחדת (ZIP)'); a.href = '/api/tools/unified'; a.style.display = 'inline-block'; a.style.marginTop = '6px'; a.style.textDecoration = 'none'; box.appendChild(a);
    note(box, 'קובץ אחד: בדיקת השלמות, כל תצוגה של כל דף, הסיכומים של החלקים החדשים והמסמכים. בלי מפתחות. הוא נוסף לייצוא הקיים ולא מחליף אותו.');
  };
  B.candlex = function (box, D) {
    var C = D.candlex || {}; h3(box, 'מה נר עשה בפנים: שיא ושפל, מה נקבע ראשון, פירוק לנרות קטנים', '/candlex', 'מבנה נר');
    if (!(C.rows || []).length) return note(box, 'הסטטיסטיקה של מבנה הנרות רצה פעם בשבוע ועוד לא רצה. העץ של כל נר (אב, בנים, נכדים) זמין בדף "מבנה נר" מרגע שהמאגר קיים.');
    table(box, ['טווח', 'נרות', 'טווח חציוני (שפל עד שיא)', 'עלייה חציונית מהפתיחה', 'ירידה חציונית מהפתיחה', 'השיא נקבע לפני השפל', 'כלל "צבע הנר" צדק', 'סדר לא ידוע'], C.rows, function (r, td) {
      var a = el('a', null, r.he || r.name); a.href = '/candlex?tf=' + r.safe; td(a); if (r.error) { var c = td(r.error, 'bad wrap'); c.colSpan = 7; return; }
      td(num(r.candles, 0)); td(pct(r.range_p50, 3)); td(pct(r.up_p50, 3)); td(pct(r.down_p50, 3)); td(pct(r.high_first_pct, 1)); td(pct(r.colour_rule_right_pct, 1)); td(r.unknown_order == null ? '—' : num(r.unknown_order, 0));
    });
    note(box, 'הסדר בין השיא לשפל נמדד מהדקות שבתוך הנר, לא מונח מצבע הנר. העמודה "כלל צבע הנר צדק" מראה כמה פעמים ההנחה הישנה הייתה נכונה.');
  };
  B.words = function (box, D) {
    h3(box, 'המילים של המדידה, הלקחים והחותמת'); table(box, ['מילה', 'מה היא אומרת'], D.glossary || [], function (r, td) { td(r[0]); td(r[1], 'wrap'); });
  };
  B.ai = function (box, D) {
    h3(box, 'מה מוח ה-AI קורא מהמדידה, מהלקחים ומהחותמת', '/measure'); note(box, 'בהקשר של כל החלטה: תקציר המדידה (ברוטו, נטו, בר-מימוש), הלומד על 28 הטווחים, פער הביצוע, מעגל הטעויות והחותמת של כל מסלול. ולשאלות: חמישה כלים חדשים: history_full (נרות מכל טווח), measured (מדידת טווח), gap, lessons, candle_inside (מה נר עשה בפנים).');
  };
  var KINDS = {
    overview: ['order', 'stamp', 'loop', 'hist', ['gates', { last: false }], 'parts'], live: ['mode', 'loop', 'inforce', 'stamp', 'orders', 'gates', 'targets'], ai: ['ai', 'order', ['frames', { alive: true }], 'loop', 'gap', 'parts'],
    plan: ['order', 'frames', 'targets', 'stamp'], orders: ['orders', 'stamp', 'gates'], risk: ['order', 'costs', 'stamp', 'gates', 'loop'], errors: ['order', 'bysrc', 'gap', 'gates', ['frames', { alive: true }]],
    ready: ['parts', 'ready', 'inforce', 'unified'], frames: ['order', 'hist', 'frames', 'candlex'], system: ['hist', 'parts', 'unified', 'words']
  };
  var host = null;
  function draw(D) {
    host.textContent = ''; var kind = host.getAttribute('data-x28') || 'overview', h = el('h2', null, 'מדידה, לקחים וחותמת'); host.appendChild(h);
    var card = el('div', 'c x28'); host.appendChild(card);
    if (D._view && D._view.age_s != null) card.appendChild(el('div', 'm', 'עודכן לפני ' + Math.round(D._view.age_s) + ' שניות' + (D._view.state === 'stale' ? ' (מחושב מחדש ברקע)' : '')));      // V0.11 F3 (FB-11): the view's age
    var links = el('div', 'm'); links.appendChild(document.createTextNode('הדפים המלאים: '));
    [['/hist28', 'היסטוריה מלאה'], ['/candlex', 'מבנה נר'], ['/measure', 'אחוז נמדד'], ['/gap', 'פער ביצוע'], ['/lessons', 'מעגל הטעויות'], ['/unified', 'תמונת מערכת']].forEach(function (x, i) { if (i) links.appendChild(document.createTextNode(' · ')); var a = el('a', null, x[1]); a.href = x[0]; links.appendChild(a); });
    card.appendChild(links);
    (KINDS[kind] || KINDS.overview).forEach(function (b) { var name = typeof b === 'string' ? b : b[0], opt = typeof b === 'string' ? null : b[1]; try { B[name](card, D, opt); } catch (e) { note(card, 'החלק "' + name + '" לא הוצג: ' + e.message, 'bad'); } });
  }
  function load() {
    fetch('/api/x28', { cache: 'no-store' }).then(function (r) { return r.json(); }).then(function (D) { if (D && D.computing) { if (!host.firstChild) host.appendChild(el('div', 'm', D.why || '')); setTimeout(load, 5000); return; }      // V0.11 F3 fix round (FB-11): asked again
      if (D && D.ok) draw(D); else { host.textContent = ''; host.appendChild(el('div', 'm', 'חלקי המדידה, הלקחים והחותמת עוד לא עלו.')); } })
      .catch(function () { if (!host.firstChild) host.appendChild(el('div', 'm', 'הבוט לא ענה לכרטיס של המדידה, הלקחים והחותמת.')); });
  }
  ready(function () { host = document.getElementById('x28card'); if (!host) return; load(); setInterval(function () { if (!document.hidden && !host.querySelector('button:disabled')) load(); }, 120000); });
  window.X28 = { blocks: Object.keys(B), kinds: KINDS };
})();
