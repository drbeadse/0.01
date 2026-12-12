/* 8.1: the bot's charts, on TradingView's lightweight-charts (Apache 2.0, served from this computer: /vendor/lightweight-charts.js).
   BTCChart.price(el, opts)  candles + volume, timeframes, crosshair readout, order markers and price lines (resting orders, targets).
   BTCChart.lines(el, opts)  several value series (accounts) with a legend to switch each one, log or linear scale, readout.
   Times arrive in UTC seconds and are shown in this computer's local time. */
(function () {
  var LW = null;
  function css(v, d) { var x = getComputedStyle(document.documentElement).getPropertyValue(v); return (x && x.trim()) || d; }
  function theme() {
    return { bg: css('--panel', '#fff'), fg: css('--fg-2', '#46536a'), grid: css('--line', '#e2e7ef'), up: css('--up', '#0f8a5f'), dn: css('--dn', '#d1384a'),
             acc: css('--accent', '#3355e0'), warn: css('--warn', '#b26a00'), muted: css('--fg-3', '#7a869a') };
  }
  var TZ = -new Date().getTimezoneOffset() * 60;          // local time on the axis
  function loc(t) { return Math.floor(t) + TZ; }
  function load(cb) {
    if (window.LightweightCharts) { LW = window.LightweightCharts; return cb(); }
    var s = document.createElement('script'); s.src = '/vendor/lightweight-charts.js'; s.onload = function () { LW = window.LightweightCharts; cb(); };
    s.onerror = function () { cb('לא נטען רכיב הגרפים'); }; document.head.appendChild(s);
  }
  function el_(x) { return typeof x === 'string' ? document.querySelector(x) : x; }
  function frame(host, title, sub) {
    host.classList.add('chartbox'); host.innerHTML = '<div class="ch-head"><div><div class="ch-title"></div><div class="ch-sub"></div></div><div class="ch-tools"></div></div><div class="ch-body"><div class="ch-info" style="display:none"></div></div><div class="ch-legend"></div>';
    host.querySelector('.ch-title').textContent = title || ''; host.querySelector('.ch-sub').textContent = sub || '';
    return { tools: host.querySelector('.ch-tools'), body: host.querySelector('.ch-body'), info: host.querySelector('.ch-info'), legend: host.querySelector('.ch-legend'), sub: host.querySelector('.ch-sub') };
  }
  function baseOpts(h) {
    var T = theme();
    return { height: h, layout: { background: { type: 'solid', color: T.bg }, textColor: T.fg, fontFamily: 'Segoe UI, Arial, sans-serif', fontSize: 11 },
             grid: { vertLines: { color: T.grid }, horzLines: { color: T.grid } }, rightPriceScale: { borderColor: T.grid }, timeScale: { borderColor: T.grid, timeVisible: true, secondsVisible: false, rightOffset: 4 },
             crosshair: { mode: 0 }, localization: { priceFormatter: function (p) { return Math.abs(p) >= 1000 ? p.toLocaleString('en-US', { maximumFractionDigits: 0 }) : p.toLocaleString('en-US', { maximumFractionDigits: 2 }); } } };
  }
  function btn(box, txt, on, fn, title) { var b = document.createElement('button'); b.textContent = txt; if (on) b.classList.add('on'); if (title) b.title = title; b.onclick = fn; box.appendChild(b); return b; }
  function fmt(x, d) { return x == null || isNaN(x) ? '—' : Number(x).toLocaleString('en-US', { maximumFractionDigits: d == null ? 2 : d, minimumFractionDigits: d == null ? 0 : Math.min(d, 2) }); }
  function dt(t) { var d = new Date((t - TZ) * 1000); return d.toLocaleString('he-IL', { day: '2-digit', month: '2-digit', year: '2-digit', hour: '2-digit', minute: '2-digit' }); }
  var SEC = { '1m': 60, '5m': 300, '15m': 900, '1h': 3600, '4h': 14400, '1d': 86400, '1w': 604800 };
  var TFN = { '1m': 'דקה', '5m': '5 דק׳', '15m': '15 דק׳', '1h': 'שעה', '4h': '4 שעות', '1d': 'יום', '1w': 'שבוע' };
  /* 9.9.24: the 21 further frames of the 28, served from the full-history store. Keys are the safe ids (1m and 1M differ only by case).
     Months and years have no fixed length: the seconds here are only for the refresh pace; markers are placed by the candle's own open time. */
  var X28 = [['m10', '10 דק׳', 600], ['m30', '30 דק׳', 1800], ['h2', 'שעתיים', 7200], ['h3', '3 שעות', 10800], ['h6', '6 שעות', 21600], ['h10', '10 שעות', 36000], ['h12', '12 שעות', 43200],
    ['d2', 'יומיים', 172800], ['d3', '3 ימים', 259200], ['w2', 'שבועיים', 1209600], ['w3', '3 שבועות', 1814400], ['mo1', 'חודש', 2629800], ['mo2', 'חודשיים', 5259600], ['mo4', '4 חודשים', 10519200],
    ['mo6', '6 חודשים', 15778800], ['y1', 'שנה', 31557600], ['y2', 'שנתיים', 63115200], ['y3', '3 שנים', 94672800], ['y4', '4 שנים', 126230400], ['y6', '6 שנים', 189345600], ['y8', '8 שנים', 252460800]];
  var IS28 = {}; X28.forEach(function (x) { IS28[x[0]] = 1; SEC[x[0]] = x[2]; TFN[x[0]] = x[1]; });

  function price(target, o) {
    o = o || {}; var host = el_(target); if (!host) return null;
    var F = frame(host, o.title || 'מחיר ביטקוין', o.sub || ''), tf = o.tf || '15m', chart, cs, vs, lines = [], timer = null, api = {}, lastData = null;
    var tfs = o.tfs || ['1m', '5m', '15m', '1h', '4h', '1d', '1w'], tfb = {};
    tfs.forEach(function (k) { tfb[k] = btn(F.tools, TFN[k], k === tf, function () { setTf(k); }); });
    var more = null;
    if (o.more !== false) {
      more = document.createElement('select'); more.title = 'עוד 21 טווחים מתוך 28, מהמאגר המלא'; more.className = 'ch-more';
      var o0 = document.createElement('option'); o0.value = ''; o0.textContent = 'עוד טווחים…'; more.appendChild(o0);
      X28.forEach(function (x) { if (tfs.indexOf(x[0]) >= 0) return; var op = document.createElement('option'); op.value = x[0]; op.textContent = x[1]; more.appendChild(op); });
      more.onchange = function () { if (more.value) setTf(more.value); }; F.tools.appendChild(more); if (IS28[tf] && !tfb[tf]) more.value = tf;
    }
    btn(F.tools, '⤢', false, function () { chart && chart.timeScale().fitContent(); }, 'הכול');
    var logb = btn(F.tools, 'לוג', !!o.log, function () { o.log = !o.log; logb.classList.toggle('on', o.log); chart && chart.priceScale('right').applyOptions({ mode: o.log ? 1 : 0 }); }, 'סקאלה לוגריתמית');
    load(function (err) {
      if (err) { F.body.innerHTML = '<div class="ch-empty">' + err + '</div>'; return; }
      chart = LW.createChart(F.body, baseOpts(o.height || 380)); var T = theme();
      cs = chart.addCandlestickSeries({ upColor: T.up, downColor: T.dn, borderUpColor: T.up, borderDownColor: T.dn, wickUpColor: T.up, wickDownColor: T.dn });
      vs = chart.addHistogramSeries({ priceFormat: { type: 'volume' }, priceScaleId: 'vol', color: T.muted });
      chart.priceScale('vol').applyOptions({ scaleMargins: { top: .82, bottom: 0 } });
      chart.priceScale('right').applyOptions({ mode: o.log ? 1 : 0, scaleMargins: { top: .08, bottom: .2 } });
      chart.subscribeCrosshairMove(function (p) {
        var d = p && p.seriesData ? p.seriesData.get(cs) : null;
        if (!d) { F.info.style.display = 'none'; return; }
        var ch = (d.close / d.open - 1) * 100;
        F.info.style.display = 'block';
        F.info.innerHTML = dt(p.time) + ' · פ ' + fmt(d.open, 1) + ' · ג ' + fmt(d.high, 1) + ' · נ ' + fmt(d.low, 1) + ' · ס <b>' + fmt(d.close, 1) + '</b> · <span class="' + (ch >= 0 ? 'up' : 'dn') + '">' + (ch >= 0 ? '+' : '') + ch.toFixed(2) + '%</span>';
      });
      new ResizeObserver(function () { chart.applyOptions({ width: F.body.clientWidth }); }).observe(F.body);
      document.addEventListener('btcbot-theme', function () { var T = theme(); chart.applyOptions(baseOpts(o.height || 380)); cs.applyOptions({ upColor: T.up, downColor: T.dn, borderUpColor: T.up, borderDownColor: T.dn, wickUpColor: T.up, wickDownColor: T.dn }); });
      fetchData(true);
    });
    function setTf(k) { tf = k; Object.keys(tfb).forEach(function (x) { tfb[x].classList.toggle('on', x === k); }); if (more) { more.value = tfb[k] ? '' : k; more.classList.toggle('on', !tfb[k]); } fetchData(true); }
    function fetchData(fit) {
      fetch('/api/candles?tf=' + tf, { cache: 'no-store' }).then(function (r) { return r.json(); }).then(function (d) {
        if (!d.t || !d.t.length) { F.sub.textContent = d.why || 'אין עדיין נתונים'; return; }
        var C = [], V = [], T = theme();
        for (var i = 0; i < d.t.length; i++) { C.push({ time: loc(d.t[i]), open: d.o[i], high: d.h[i], low: d.l[i], close: d.c[i] }); V.push({ time: loc(d.t[i]), value: d.v[i], color: d.c[i] >= d.o[i] ? T.up + '55' : T.dn + '55' }); }
        cs.setData(C); vs.setData(V); lastData = d;
        F.sub.textContent = (o.sub ? o.sub + ' · ' : '') + TFN[tf] + ' · ' + d.t.length + ' נרות · אחרון ' + fmt(d.c[d.c.length - 1], 1) + '$';
        applyMarks();
        if (fit) chart.timeScale().fitContent();
        clearTimeout(timer); timer = setTimeout(function () { fetchData(false); }, SEC[tf] <= 900 ? 20000 : 120000);
      }).catch(function () { F.sub.textContent = 'הבוט לא ענה'; });
    }
    var marks = [], plines = [];
    function openOf(t) { var a = lastData.t, lo = 0, hi = a.length - 1; while (lo < hi) { var md = (lo + hi + 1) >> 1; if (a[md] <= t) lo = md; else hi = md - 1; } return a[lo]; }   /* 9.9.24: the open of the candle that holds t (frames without a fixed length) */
    function applyMarks() {
      if (!cs || !lastData) return;
      var s = SEC[tf], t0 = lastData.t[0], t1 = lastData.t[lastData.t.length - 1] + s, T = theme();
      var M = marks.filter(function (m) { return m.t >= t0 && m.t < t1 + s; }).map(function (m) {
        var buy = m.side === 'buy' || m.side === 'קנייה';
        return { time: loc(IS28[tf] ? openOf(m.t) : Math.floor(m.t / s) * s), position: buy ? 'belowBar' : 'aboveBar', color: m.color || (buy ? T.up : T.dn), shape: m.shape || (buy ? 'arrowUp' : 'arrowDown'), text: m.text || '' };
      }).sort(function (a, b) { return a.time - b.time; });
      cs.setMarkers(M);
      lines.forEach(function (l) { cs.removePriceLine(l); }); lines = [];
      plines.forEach(function (p) { lines.push(cs.createPriceLine({ price: p.price, color: p.color || T.acc, lineWidth: p.width || 1, lineStyle: p.style == null ? 2 : p.style, axisLabelVisible: true, title: p.title || '' })); });
    }
    api.setMarkers = function (m) { marks = (m || []).filter(function (x) { return x && x.t && isFinite(x.t); }); applyMarks(); };
    api.setLines = function (l) { plines = (l || []).filter(function (x) { return x && isFinite(x.price); }); applyMarks(); };
    api.tf = function () { return tf; }; api.refresh = function () { fetchData(false); };
    return api;
  }

  var PAL = ['#3355e0', '#f7931a', '#0f8a5f', '#d1384a', '#8e44ad', '#16a2b8', '#b26a00', '#e83e8c', '#5d6d7e', '#2ecc71', '#7f8c8d', '#c0392b'];
  function lines(target, o) {
    o = o || {}; var host = el_(target); if (!host) return null;
    var F = frame(host, o.title || '', o.sub || ''), chart, S = [], api = {}, log = o.log !== false;
    var logb = btn(F.tools, 'לוג', log, function () { log = !log; logb.classList.toggle('on', log); chart && chart.priceScale('right').applyOptions({ mode: log ? 1 : 0 }); });
    btn(F.tools, '⤢', false, function () { chart && chart.timeScale().fitContent(); }, 'הכול');
    if (o.ranges !== false) [['שנה', 365], ['3 שנים', 1095], ['5 שנים', 1826], ['הכול', 0]].forEach(function (r) {
      btn(F.tools, r[0], false, function () {
        if (!chart || !S.length) return; var d = S[0].data; if (!d.length) return;
        if (!r[1]) return chart.timeScale().fitContent();
        var end = d[d.length - 1].time, beg = typeof end === 'number' ? end - r[1] * 86400 : null;
        if (beg != null) chart.timeScale().setVisibleRange({ from: beg, to: end });
      });
    });
    function draw() {
      if (!chart) return;
      S.forEach(function (s, i) {
        if (!s.series) s.series = chart.addLineSeries({ color: s.color || PAL[i % PAL.length], lineWidth: s.width || (i === 0 ? 2.5 : 1.6), priceLineVisible: false, lastValueVisible: !s.hidden, lineStyle: s.dash ? 2 : 0 });
        s.series.setData(s.data); s.series.applyOptions({ visible: !s.hidden });
      });
      F.legend.innerHTML = '';
      S.forEach(function (s, i) {
        var lb = document.createElement('label'); var c = document.createElement('input'); c.type = 'checkbox'; c.checked = !s.hidden;
        c.onchange = function () { s.hidden = !c.checked; s.series.applyOptions({ visible: !s.hidden, lastValueVisible: !s.hidden }); };
        var i_ = document.createElement('i'); i_.style.background = s.color || PAL[i % PAL.length];
        lb.appendChild(c); lb.appendChild(i_); lb.appendChild(document.createTextNode(s.name + (s.note ? ' · ' + s.note : ''))); F.legend.appendChild(lb);
      });
      chart.timeScale().fitContent();
    }
    load(function (err) {
      if (err) { F.body.innerHTML = '<div class="ch-empty">' + err + '</div>'; return; }
      var bo = baseOpts(o.height || 360); bo.timeScale.timeVisible = !!o.intraday; chart = LW.createChart(F.body, bo);
      chart.priceScale('right').applyOptions({ mode: log ? 1 : 0 });
      chart.subscribeCrosshairMove(function (p) {
        if (!p || !p.time) { F.info.style.display = 'none'; return; }
        var h = [];
        S.forEach(function (s) { if (s.hidden || !s.series) return; var d = p.seriesData.get(s.series); if (d) h.push('<span style="color:' + (s.color) + '">●</span> ' + s.name + ' <b>' + fmt(d.value, o.digits == null ? 0 : o.digits) + (o.unit || '') + '</b>'); });
        F.info.style.display = h.length ? 'block' : 'none';
        F.info.innerHTML = (typeof p.time === 'string' ? p.time : (o.intraday ? dt(p.time) : new Date((p.time - TZ) * 1000).toLocaleDateString('he-IL'))) + '<br>' + h.join('<br>');
      });
      new ResizeObserver(function () { chart.applyOptions({ width: F.body.clientWidth }); }).observe(F.body);
      draw();
    });
    // series: [{name, color, data:[[t_or_date, value], ...], hidden, dash, note}]
    api.set = function (series) {
      S.forEach(function (s) { if (s.series && chart) chart.removeSeries(s.series); });
      S = (series || []).map(function (s, i) {
        var d = [], seen = {};
        (s.data || []).forEach(function (p) {
          var t = p[0], v = p[1]; if (v == null || !isFinite(v) || (log && v <= 0)) return;
          var tt = typeof t === 'number' ? loc(t) : t; if (seen[tt]) return; seen[tt] = 1; d.push({ time: tt, value: v });
        });
        d.sort(function (a, b) { return (a.time > b.time) - (a.time < b.time); });
        return { name: s.name, color: s.color || PAL[i % PAL.length], data: d, hidden: !!s.hidden, dash: s.dash, width: s.width, note: s.note };
      });
      draw();
    };
    return api;
  }
  window.BTCChart = { price: price, lines: lines, palette: PAL };
})();
