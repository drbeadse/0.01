/* 7.3: explanations on every page. Each label (table header, card label, section title, the label cell of a two-column table)
   that has an entry in the glossary gets a small ⓘ: hover shows the short meaning, a click opens the full explanation, and
   "עוד" goes to the explanations page. The page's own code is not changed. With ?glcheck=1 the labels without an entry are
   written into the page (for the coverage test). */
(function () {
  if (window.__gl) return; window.__gl = 1;
  var MAP = {}, BYID = {}, MISS = {}, HIT = 0, T = null, BOX = null;
  var check = /[?&]glcheck=1/.test(location.search);
  function norm(t) {
    return (t || '').replace(/[‎‏‪-‮]/g, '').replace(/[ⓘ▲▼]/g, '').replace(/\s+/g, ' ').trim().replace(/[:：]$/, '').trim();
  }
  function variants(t) {
    var a = [], add = function (x) { x = norm(x); if (x && a.indexOf(x) < 0) a.push(x); };
    add(t);
    var x = t.replace(/^[\dא-ת]{1,2}\s*·\s*/, ''); add(x);                       // "3 · title" -> "title"
    var y = x.replace(/\s*\([^)]*\)\s*/g, ' '); add(y);                          // drop "(...)"
    var z = y.replace(/\s*(\$|%|BTC|UTC|פי|נק'|ימים|דקות|שניות)\s*$/g, ''); add(z);  // drop a trailing unit
    add(z.replace(/\s*(\$|%)\s*$/g, ''));
    add(x.split(':')[0]); add(y.split(' · ')[0]); add(y.split(',')[0]);
    return a;
  }
  var PRE = [];                          // [prefix, entry], longest first: labels that carry a live value after a fixed start
  function find(t) {
    var v = variants(t);
    for (var i = 0; i < v.length; i++) { var e = MAP[v[i].toLowerCase()]; if (e) return e; }
    var lt = norm(t).toLowerCase();
    for (var j = 0; j < PRE.length; j++) if (lt.indexOf(PRE[j][0]) == 0) return PRE[j][1];
    return null;
  }
  function sentence(t) { return t.length > 34 && (/[.!?]$/.test(t) || /\. /.test(t)); }   // an explanation already, not a label
  function css() {
    var s = document.createElement('style');
    s.textContent = '.glq{display:inline-block;margin-inline-start:4px;font-size:11px;line-height:1;opacity:.55;cursor:help;text-decoration:none;color:inherit;font-weight:400}' +
      '.glq:hover{opacity:1;color:#1e88e5}' +
      '#glbox{position:fixed;z-index:9999;max-width:420px;background:Canvas;color:CanvasText;border:1px solid #8888;border-radius:10px;box-shadow:0 6px 24px #0004;padding:12px 14px;font-size:13px;line-height:1.55;white-space:normal;text-align:start}' +
      '#glbox b{font-size:14px}#glbox .gs{margin:6px 0}#glbox .gr{margin:6px 0;padding:6px 8px;border-radius:6px;background:#1e88e514}#glbox a{color:#1e88e5}#glbox .gx{float:left;cursor:pointer;opacity:.6;margin-right:8px}';
    document.head.appendChild(s);
  }
  function esc(t) { return String(t == null ? '' : t).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function show(e, ev) {
    if (!BOX) { BOX = document.createElement('div'); BOX.id = 'glbox'; document.body.appendChild(BOX); }
    BOX.innerHTML = '<span class="gx" title="סגור">✕</span><b>' + esc(e.term) + '</b><div class="gs">' + esc(e.short) + '</div>' +
      (e.how ? '<div class="gs"><b style="font-size:12px">איך מחושב:</b> ' + esc(e.how) + '</div>' : '') +
      (e.read ? '<div class="gr"><b style="font-size:12px">איך לקרוא:</b> ' + esc(e.read) + '</div>' : '') +
      '<a href="/help#' + encodeURIComponent(e.id) + '">עוד בדף ההסברים ←</a>';
    BOX.style.display = 'block';
    var r = ev.target.getBoundingClientRect(), w = Math.min(420, window.innerWidth - 20);
    BOX.style.width = w + 'px';
    var left = Math.min(Math.max(10, r.left - w / 2), window.innerWidth - w - 10), top = r.bottom + 8;
    BOX.style.left = left + 'px'; BOX.style.top = top + 'px';
    var h = BOX.getBoundingClientRect().height; if (top + h > window.innerHeight - 10) BOX.style.top = Math.max(10, r.top - h - 8) + 'px';
    BOX.querySelector('.gx').onclick = function () { BOX.style.display = 'none'; };
  }
  document.addEventListener('click', function (ev) {
    var q = ev.target.closest && ev.target.closest('.glq');
    if (q) { ev.preventDefault(); ev.stopPropagation(); var e = BYID[q.getAttribute('data-gl')]; if (e) show(e, ev); return; }
    if (BOX && BOX.style.display == 'block' && !(ev.target.closest && ev.target.closest('#glbox'))) BOX.style.display = 'none';
  }, true);
  document.addEventListener('keydown', function (ev) { if (ev.key == 'Escape' && BOX) BOX.style.display = 'none'; });
  function own(el) {                     // the element's own text, without our marks
    var t = ''; el.childNodes.forEach(function (n) { if (n.nodeType == 3) t += n.textContent; else if (n.nodeType == 1 && !n.classList.contains('glq') && n.tagName != 'INPUT' && n.tagName != 'SELECT' && n.tagName != 'BUTTON') t += n.textContent; });
    return t;
  }
  function targets() {
    var out = [];
    document.querySelectorAll('th, .l, h1, h2, h3, summary, .k2, label, b.lbl').forEach(function (el) { out.push(el); });
    document.querySelectorAll('table').forEach(function (tb) {
      if (tb.rows.length > 120 || tb.id == 'olist') return;
      for (var i = 0; i < tb.rows.length; i++) { var r = tb.rows[i]; if (r.cells.length == 2 && r.cells[0].tagName == 'TD') out.push(r.cells[0]); }
    });
    return out;
  }
  function scan() {
    T = null; if (!document.body) return;
    targets().forEach(function (el) {
      if (el.closest('#glbox') || el.closest('.topnav') || el.closest('[data-nogl]')) return;
      var t = norm(own(el)); if (!t || t.length > 120 || t == '—' || sentence(t)) return;
      if (el.getAttribute('data-glt') == t) return;            // done for this text
      var old = el.querySelector(':scope > .glq'); if (old) old.remove();
      el.setAttribute('data-glt', t);
      var e = find(t);
      if (e) {
        var a = document.createElement('a'); a.className = 'glq'; a.textContent = 'ⓘ'; a.href = '/help#' + encodeURIComponent(e.id); a.title = e.short; a.setAttribute('data-gl', e.id); a.setAttribute('aria-label', 'הסבר: ' + e.term);
        el.appendChild(a); HIT++;
      } else if (/[֐-׿]/.test(t) && !/^[\d\s.,:+\-−%$()\/]+$/.test(t)) { MISS[t] = (MISS[t] || 0) + 1; }
    });
    if (check) { var p = document.getElementById('__glmiss'); if (!p) { p = document.createElement('pre'); p.id = '__glmiss'; p.style.display = 'none'; document.body.appendChild(p); } p.textContent = JSON.stringify({ page: location.pathname, hit: HIT, miss: Object.keys(MISS) }); }
    window.__glMiss = MISS; window.__glHit = HIT;
  }
  function later() { if (!T) T = setTimeout(scan, 350); }
  fetch('/api/glossary').then(function (r) { return r.json(); }).then(function (g) {
    (g.entries || []).forEach(function (e) {
      BYID[e.id] = e;
      [e.term].concat(e.aliases || []).forEach(function (k) { k = norm(k).toLowerCase(); if (k && !MAP[k]) MAP[k] = e; });
      (e.prefixes || []).forEach(function (k) { PRE.push([norm(k).toLowerCase(), e]); });
    });
    PRE.sort(function (a, b) { return b[0].length - a[0].length; });
    window.__glossary = g; css(); scan();
    new MutationObserver(function (m) {
      for (var i = 0; i < m.length; i++) { var n = m[i].target; if (n && n.id != 'glbox' && !(n.closest && n.closest('#glbox')) && !(n.classList && n.classList.contains('glq'))) { later(); return; } }
    }).observe(document.body, { childList: true, subtree: true, characterData: true });
  }).catch(function () { });
})();
