/* V0.02: the authority card (authority.py), on the live and the loop pages. One element, <section id="authcard"></section>.
   It reads /api/loop (the authority's state) and posts /api/loop/authority with the page's token. Turning it on asks once. */
(function () {
  var LAST = null;      // V0.10: the last answer; the card is redrawn right after it, which erased it at once (the click looked like nothing)
  function el(t, c, x) { var e = document.createElement(t); if (c) e.className = c; if (x != null) e.textContent = x; return e; }
  function tok() { var m = document.querySelector('meta[name=bot-token]'); return m ? m.content : ''; }
  function post(action, kind) {      // V0.11 (S0-21): 'approve' carries the proposal's kind and the click approval
    var b = kind ? { action: action, kind: kind, confirm: 'אישור בלחיצה' } : { action: action };
    return fetch('/api/loop/authority', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-Bot-Token': tok() }, body: JSON.stringify(b) })
      .then(function (r) { return r.json(); }).catch(function () { return { ok: false, error: 'הבוט לא ענה' }; });
  }
  function draw(host, A) {
    host.textContent = ''; A = A || {};
    host.appendChild(el('h2', null, 'סמכות לשפר את הכסף האמיתי'));
    var box = el('div', 'c w'); host.appendChild(box);
    var on = !!A.on, fr = A.frozen;
    box.appendChild(el('div', on ? (fr ? 'alert a-bad' : 'alert a-ok') : 'm',
      on ? (fr ? 'קפואה: ' + fr.why + ' (מאז ' + fr.t + '). אין הגדלות ואין קידומים; הקטנת סיכון ממשיכה.' : 'פעילה מאז ' + A.at + '. מעטפת: כל החשבון, ירידה מרבית ' + ((A.limits || {}).max_dd_pct || 20) + '% מהשיא, ' + ((A.limits || {}).max_day_loss_pct || 5) + '% ביום.')
         : (A.reduce_only ? 'כבויה. כשהיא פעילה: מסלול שהמבחן שלו לא מחזיק 3 ימים והוא מאחורי V7 מושהה והכסף שלו עובר לליבה; לקח מהדק שסיים את הצל מקודם. כל הגדלה (מוח ה-AI, הליבה עוקבת אחרי מועמד, ניסוי, לקח מרחיב) מוצעת לך כאן עם כפתור אישור ונכנסת לתוקף 24 שעות אחרי האישור. כל פעולה נשלחת אליך.'
            : 'כבויה. כשהיא פעילה: מסלול שהמבחן שלו לא מחזיק 3 ימים והוא מאחורי V7 מושהה והכסף שלו עובר לליבה; מועמד בלולאה עולה בהדרגה (25%, 50%, 100%); לקח שסיים את הצל מקודם; מוח ה-AI מקבל סמכות כשהוא מועמד. כל פעולה נשלחת אליך.')));
    if (A.auto_he) box.appendChild(el('div', 'm wrap', 'לפי המתגים עכשיו: ' + A.auto_he));      // V0.11 stage 2 (S2E fix round): what is done by itself and what waits for you
    if (on && A.dd_pct != null) box.appendChild(el('div', 'm', 'ירידה מהשיא עכשיו: ' + A.dd_pct + '% · היום: ' + (A.day_pct || 0) + '%'));
    var row = el('div', 'row'); box.appendChild(row);
    var msg = el('span', LAST ? LAST.cls : 'm', LAST && Date.now() - LAST.at < 120000 ? LAST.t : '');
    function btn(t, action, ask, cls, kind, where) {
      var b = el('button', cls || 's', t); b.onclick = function () {
        if (ask && !confirm(ask)) { LAST = { t: t + ': בוטל, לא נשלח דבר', cls: 'm', at: Date.now() }; msg.textContent = LAST.t; return; } msg.textContent = 'שולח…';
        post(action, kind).then(function (r) { LAST = { t: t + ': ' + (r.ok ? (r.pending ? (r.note || 'ממתין 24 שעות') : 'בוצע' + (r.ended && r.note ? '. ' + r.note : '')) : 'לא בוצע · ' + (r.error || '')), cls: r.ok ? 'm ok' : 'm bad', at: Date.now() }; msg.textContent = LAST.t; msg.className = LAST.cls; load(host); });
      }; (where || row).appendChild(b);
    }
    if (!on) btn('הפעל סמכות מלאה במעטפת', 'on', A.auto_he ? 'להפעיל את הסמכות? מעטפת של כל החשבון, עצירה בירידה של 20%. ' + A.auto_he + ' כל פעולה תישלח אליך, ולחיצה אחת מכבה הכול.' : 'להפעיל את הסמכות? המערכת תוכל להשהות מסלול, להעביר כסף לליבה, לקדם לקחים ולהגדיל מועמדים בתוך מעטפת של כל החשבון, ותיעצר בירידה של 20%. כל פעולה תישלח אליך, ולחיצה אחת מכבה הכול.', 's p');
    else btn('כבה את הסמכות', 'off', 'לכבות את הסמכות? שום דבר לא יימכר בגלל זה.');
    if (fr) btn('שחרר את ההקפאה', 'release', 'לשחרר את ההקפאה? השיא יימדד מעכשיו.');
    row.appendChild(msg);
    var props = A.proposals || [];      // V0.11 (S0-21): what the authority proposes and does not do by itself (a list, or the stored {kind: proposal})
    if (!Array.isArray(props)) props = Object.keys(props).map(function (k) { return props[k]; });
    if (on && props.length) {
      box.appendChild(el('div', 'm', 'הצעות של הסמכות שמחכות לאישור שלך (העלאה נכנסת לתוקף 24 שעות אחרי האישור, ואפשר לבטל אותו עד אז בדף בקרה; הורדת סיכון חלה מיד). לדחות הצעה: בדף הכללים, "הצעות פתוחות":'));
      props.forEach(function (p) {
        var pr = el('div', 'prop'); pr.appendChild(el('div', 'm wrap', p.text)); box.appendChild(pr);
        btn('אשר: ' + (p.he || p.kind), 'approve', 'לאשר? ' + p.text + (p.dir === 'lower' ? ' (חל מיד)' : ''), 's', p.kind, pr);
      });
    }
    var acts = A.actions || [];
    if (acts.length) {
      var t = el('table'), th = el('thead'), tr = el('tr'); ['מתי', 'פעולה', 'מה'].forEach(function (h) { tr.appendChild(el('th', null, h)); }); th.appendChild(tr); t.appendChild(th);
      var tb = el('tbody'); acts.forEach(function (a) { var r = el('tr'); r.appendChild(el('td', null, a.t)); r.appendChild(el('td', null, a.action)); r.appendChild(el('td', 'wrap', a.text)); tb.appendChild(r); });
      t.appendChild(tb); box.appendChild(t);
    }
  }
  function load(host) {
    fetch('/api/loop', { cache: 'no-store' }).then(function (r) { return r.json(); }).then(function (D) { draw(host, D.authority); })
      .catch(function () { host.textContent = ''; host.appendChild(el('div', 'm', 'הבוט לא ענה לכרטיס הסמכות.')); });
  }
  function start() { var h = document.getElementById('authcard'); if (h) { load(h); setInterval(function () { load(h); }, 30000); } }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
})();
