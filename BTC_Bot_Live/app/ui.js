/* 8.1: the shared top bar of every page: grouped navigation, the active page, live price and account chips, light/dark theme.
   Browser storage is optional (try/catch): without it the theme simply follows Windows. */
(function () {
  var TH = 'btcbot_theme';
  function getTheme() { try { return localStorage.getItem(TH) || 'auto'; } catch (e) { return 'auto'; } }
  function setTheme(t) { try { localStorage.setItem(TH, t); } catch (e) { } apply(t); }
  function apply(t) { var r = document.documentElement; if (t === 'auto') r.removeAttribute('data-theme'); else r.setAttribute('data-theme', t); document.dispatchEvent(new CustomEvent('btcbot-theme')); }
  apply(getTheme());
  function ready(f) { if (document.readyState !== 'loading') f(); else document.addEventListener('DOMContentLoaded', f); }
  ready(function () {
    var path = location.pathname.replace(/\/$/, '') || '/';
    var bar = document.getElementById('appbar');
    if (!bar) return;
    bar.querySelectorAll('a[data-p]').forEach(function (a) {
      if (a.getAttribute('data-p') === path) { a.classList.add('on'); var g = a.closest('details.grp'); if (g) g.classList.add('on'); }
    });
    // one menu open at a time; a click outside closes it
    bar.querySelectorAll('details.grp').forEach(function (d) {
      d.addEventListener('toggle', function () { if (d.open) bar.querySelectorAll('details.grp').forEach(function (o) { if (o !== d) o.open = false; }); });
    });
    document.addEventListener('click', function (e) { if (!e.target.closest('#appbar details.grp')) bar.querySelectorAll('details.grp[open]').forEach(function (d) { d.open = false; }); });
    var tb = document.getElementById('ui-theme');
    if (tb) {
      var P = { auto: '<circle cx="8" cy="8" r="6.5" fill="none" stroke="currentColor" stroke-width="1.5"/><path d="M8 1.5a6.5 6.5 0 0 1 0 13z" fill="currentColor"/>',
                light: '<circle cx="8" cy="8" r="3.2" fill="currentColor"/><g stroke="currentColor" stroke-width="1.4" stroke-linecap="round"><path d="M8 1v2M8 13v2M1 8h2M13 8h2M3 3l1.4 1.4M11.6 11.6L13 13M3 13l1.4-1.4M11.6 4.4L13 3"/></g>',
                dark: '<path d="M11.5 10.8A5.5 5.5 0 0 1 5.2 4.5 5.5 5.5 0 1 0 11.5 10.8z" fill="currentColor"/>' };
      var names = { auto: 'ערכת צבעים: לפי Windows', light: 'ערכת צבעים: בהירה', dark: 'ערכת צבעים: כהה' };
      var show = function () { var t = getTheme(); tb.innerHTML = '<svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true">' + P[t] + '</svg>'; tb.title = names[t]; };
      show(); tb.addEventListener('click', function () { var t = getTheme(); setTheme(t === 'auto' ? 'light' : t === 'light' ? 'dark' : 'auto'); show(); });
    }
    var px = document.getElementById('ui-px'), md = document.getElementById('ui-mode'), vv = document.getElementById('ui-ver'), last = null;
    function fmt(x) { return x == null ? '—' : Number(x).toLocaleString('en-US', { maximumFractionDigits: 0 }); }
    function tick() {
      fetch('/api/bar', { cache: 'no-store' }).then(function (r) { return r.json(); }).then(function (d) {
        if (px) {
          var arrow = (last != null && d.price != null) ? (d.price > last ? '▲' : d.price < last ? '▼' : '') : '';
          px.innerHTML = '<span class="dot"></span>BTC <b>' + fmt(d.price) + '$</b> ' + arrow; px.className = 'chip ' + (d.ws === 'מחובר' ? 'live' : '');
          px.title = 'מחיר Bitstamp · ' + (d.ws || '') + (d.phase ? ' · ' + d.phase : ''); if (d.price != null) last = d.price;
        }
        if (md) {
          var m = d.mode === 'live' ? 'כסף אמיתי' : d.mode === 'shadow' ? 'צל' : 'כבוי';
          md.innerHTML = '<span class="dot"></span>' + m + (d.equity != null ? ' · <b>' + Number(d.equity).toFixed(2) + '$</b>' : '') + (d.harvest && d.harvest !== 'off' ? ' · קציר: ' + ({ real: 'אמיתי', shadow: 'צל', paused: 'מושהה' }[d.harvest] || d.harvest) : '');
          md.className = 'chip ' + (d.mode === 'live' ? 'live' : d.mode === 'shadow' ? 'paper' : '');
        }
        if (vv && d.version) vv.textContent = /^0\./.test(d.version) ? 'V' + d.version : d.version;      // V0.01: the new numbering shows as V0.01
        // V0.11 F4 (FB-15): critical events (stops, engine errors, integrity alarms, real-money losses) that no phone channel delivered: on every page until one does
        var ab = document.getElementById('ui-alerts');
        if (d.alerts && d.alerts.unsent) {
          if (!ab) { ab = document.createElement('div'); ab.id = 'ui-alerts'; ab.setAttribute('role', 'alert'); ab.style.cssText = 'margin:6px 0;padding:8px 12px;border-radius:8px;background:#c6282822;border:1px solid #c62828;font-size:14px'; bar.parentNode.insertBefore(ab, bar.nextSibling); }
          var L = d.alerts.last || {};
          ab.textContent = '⚠ ' + d.alerts.unsent + ' התראות קריטיות לא הגיעו לטלפון (' + (d.alerts.why || '') + ')' + (L.text ? ': ' + L.ts + ' · ' + L.text : '') + ' · ';
          var lk = document.createElement('a'); lk.href = '/control#alerts'; lk.textContent = d.alerts.configured ? 'בדוק את הערוץ בדף הבקרה' : 'הגדר התראות לטלפון בדף הבקרה'; ab.appendChild(lk);
        } else if (ab) { ab.remove(); }
        // V0.11 (release check): config.json cannot be read and the bot runs on the settings from before: on every page until it is repaired
        var cn = document.getElementById('ui-config-note');
        if (d.config_note) {
          if (!cn) { cn = document.createElement('div'); cn.id = 'ui-config-note'; cn.setAttribute('role', 'alert'); cn.style.cssText = 'margin:6px 0;padding:8px 12px;border-radius:8px;background:#c6282822;border:1px solid #c62828;font-size:14px'; bar.parentNode.insertBefore(cn, bar.nextSibling); }
          cn.textContent = '⚠ ' + d.config_note;
        } else if (cn) { cn.remove(); }
      }).catch(function () { if (px) px.className = 'chip'; });
    }
    var bk = document.createElement('span'); bk.className = 'chip'; bk.id = 'ui-books'; bk.title = 'שני ספרים: החשבון האמיתי בדולרים, בביטקוין ומול קו הסל (חצי-חצי מההתחלה)'; bk.textContent = '₿/$ —';
    if (md && md.parentNode) md.parentNode.insertBefore(bk, md.nextSibling);
    function books() {
      fetch('/api/books', { cache: 'no-store' }).then(function (r) { return r.json(); }).then(function (b) {
        if (b && b.computing) { bk.textContent = 'שני ספרים: מחושב…'; setTimeout(books, 5000); return; }      // V0.11 F3 fix round (FB-11): asked again
        if (!b || !b.ok) { bk.textContent = 'שני ספרים: ' + ((b && b.why) || '—'); return; }
        var L = b.live || {}; var ex = L.excess_usd != null ? L.excess_usd : b.excess_usd;
        bk.innerHTML = '<bdi>$ <b>' + Number(L.value != null ? L.value : b.value).toFixed(2) + '</b></bdi> · <bdi>₿ <b>' + Number(b.btc_now).toFixed(6) + '</b></bdi> · ' + (ex >= 0 ? 'מעל' : 'מתחת ל') + 'קו הסל <bdi><b>' + Number(Math.abs(ex)).toFixed(2) + '$</b></bdi>';
        bk.className = 'chip ' + (ex >= 0 ? 'live' : '');
        if (b._view && b._view.age_s != null) bk.title = 'שני ספרים: החשבון האמיתי בדולרים, בביטקוין ומול קו הסל (חצי-חצי מההתחלה) · עודכן לפני ' + Math.round(b._view.age_s) + ' שניות';      // V0.11 F3 (FB-11)
      }).catch(function () {});
    }
    tick(); setInterval(tick, 10000); books(); setInterval(books, 60000);
  });
})();
