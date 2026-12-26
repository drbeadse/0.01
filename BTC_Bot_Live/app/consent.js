/* V0.03: approvals without typing (consent.py). Every page that used to ask for a typed phrase calls approve(kind, text, extra):
   - an ordinary action: a confirm window; the answer is the click value the server accepts.
   - a critical action (selling everything, real money on, margin with real money, keys in a file, going on after a halt or a second
     copy, deleting an account): the server makes a one-time ticket with a preview of exactly what will happen; a window shows it, and its
     confirm button opens after 3 seconds. The ticket is good once, for that action only, for a minute.
   approve() resolves to the value to send as "confirm", or null when the user cancelled. */
(function () {
  var CLICK = 'אישור בלחיצה', KINDS = null;
  function tok() { var m = document.querySelector('meta[name=bot-token]'); return m ? m.content : ''; }
  function el(t, css, x) { var e = document.createElement(t); if (css) e.style.cssText = css; if (x != null) e.textContent = x; return e; }
  function kinds(fresh) {
    if (KINDS && !fresh) return Promise.resolve(KINDS);
    return fetch('/api/control', { cache: 'no-store' }).then(function (r) { return r.json(); })
      .then(function (j) { KINDS = ((j || {}).consent || {}).kinds || {}; return KINDS; }).catch(function () { KINDS = {}; return KINDS; });
  }
  function modal(t, msg) {
    return new Promise(function (res) {
      var bg = el('div', 'position:fixed;inset:0;background:rgba(0,0,0,.55);z-index:9999;display:flex;align-items:center;justify-content:center');
      var bx = el('div', 'background:#1b1f27;color:#e8e8e8;border:1px solid #c0392b;border-radius:10px;padding:18px;max-width:520px;width:92%;direction:rtl;font-size:15px;line-height:1.6');
      bx.appendChild(el('div', 'font-weight:bold;font-size:17px;margin-bottom:6px', t.he || 'אישור'));
      if (t.what) bx.appendChild(el('div', 'opacity:.85;margin-bottom:8px', t.what));
      if (msg) bx.appendChild(el('div', 'margin-bottom:8px', msg));
      ((t.preview || {}).lines || []).forEach(function (l) { bx.appendChild(el('div', 'background:#2a2f3a;border-radius:6px;padding:6px 9px;margin:4px 0', l)); });
      var row = el('div', 'display:flex;gap:10px;margin-top:14px;justify-content:flex-start');
      var ok = el('button', 'background:#c0392b;color:#fff;border:0;border-radius:6px;padding:8px 16px;font-size:15px;cursor:pointer', '');
      var no = el('button', 'background:#3a3f4b;color:#fff;border:0;border-radius:6px;padding:8px 16px;font-size:15px;cursor:pointer', 'ביטול');
      var left = Math.max(1, t.wait_s || 3); ok.disabled = true; ok.style.opacity = .5; ok.textContent = 'אשר (' + left + ')';
      var iv = setInterval(function () {
        left -= 1;
        if (left <= 0) { clearInterval(iv); ok.disabled = false; ok.style.opacity = 1; ok.textContent = 'אשר'; } else ok.textContent = 'אשר (' + left + ')';
      }, 1000);
      function done(v) { clearInterval(iv); document.body.removeChild(bg); res(v); }
      ok.onclick = function () { if (!ok.disabled) done(t.ticket); }; no.onclick = function () { done(null); };
      bg.onclick = function (e) { if (e.target === bg) done(null); };
      row.appendChild(ok); row.appendChild(no); bx.appendChild(row);
      bx.appendChild(el('div', 'opacity:.6;font-size:12px;margin-top:8px', 'האישור תקף לפעם אחת ולפעולה הזו בלבד, לדקה.'));
      bg.appendChild(bx); document.body.appendChild(bg);
    });
  }
  window.CONSENT_CLICK = CLICK;
  window.approve = function (kind, msg, extra) {
    return kinds().then(function (K) { return (K[kind] || {}).fresh ? kinds(true).then(function (F) { return F[kind] ? F : null; }) : K; }).then(function (K) {      // V0.11 FINB: a text with numbers of now is read again at the click
      if (!K) { alert('הבוט לא ענה'); return null; }      // (its numbers could not be read: nothing is approved unseen)
      var k = K[kind] || {};
      if (!k.critical) return window.confirm(msg || ((k.he || 'לאשר') + '? ' + (k.what || ''))) ? CLICK : null;
      return fetch('/api/consent/ticket', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-Bot-Token': tok() },
                                            body: JSON.stringify(Object.assign({ kind: kind }, extra || {})) })
        .then(function (r) { return r.json(); })
        .then(function (t) { if (!t || !t.ok) { alert((t && t.error) || 'לא התקבל אישור מהבוט'); return null; } return modal(t, msg); })
        .catch(function () { alert('הבוט לא ענה'); return null; });
    });
  };
})();
