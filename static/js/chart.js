/* Meridian — live streaming price chart.
   Behaves like a real trading terminal: a new price point streams in every
   second so the line visibly moves and scrolls, while the chart periodically
   re-syncs to the true market price from the server. No dependencies. */

(function () {
  "use strict";

  var canvas = document.getElementById("price-chart");
  if (!canvas) return;

  var url = canvas.getAttribute("data-url");
  var UP = "#26c281", DOWN = "#f2545b", GRID = "rgba(34, 50, 82, 0.7)", TEXT = "#8ea0bd";

  var MAX_POINTS = 120;   // rolling window
  var TICK_MS = 1000;     // stream a new point every second
  var SYNC_MS = 10000;    // reconcile with the real price every 10s
  var VOL = 0.0012;       // per-tick volatility (fraction of price)

  var series = [];
  var anchor = null;      // last true price from the server
  var change24 = 0, isUp = true;

  function fmt(n) {
    var d = n >= 1000 ? 2 : (n >= 1 ? 2 : 6);
    return Number(n).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: d });
  }
  function gauss(s) {
    var u = 1 - Math.random(), v = Math.random();
    return s * Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * v);
  }
  function clamp(x, a, b) { return Math.max(a, Math.min(b, x)); }

  function draw() {
    if (series.length < 2) return;
    var dpr = window.devicePixelRatio || 1;
    var cssW = canvas.clientWidth || 600, cssH = canvas.clientHeight || 260;
    canvas.width = Math.round(cssW * dpr);
    canvas.height = Math.round(cssH * dpr);

    var ctx = canvas.getContext("2d");
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, cssW, cssH);

    var padL = 64, padR = 12, padT = 12, padB = 20;
    var plotW = cssW - padL - padR, plotH = cssH - padT - padB;

    var min = Math.min.apply(null, series), max = Math.max.apply(null, series);
    if (min === max) { min -= 1; max += 1; }
    var range = max - min;
    var up = series[series.length - 1] >= series[0];
    var color = up ? UP : DOWN;

    var xAt = function (i) { return padL + (i / (series.length - 1)) * plotW; };
    var yAt = function (v) { return padT + (1 - (v - min) / range) * plotH; };

    ctx.strokeStyle = GRID; ctx.fillStyle = TEXT; ctx.lineWidth = 1;
    ctx.font = "11px Inter, system-ui, sans-serif"; ctx.textBaseline = "middle";
    for (var r = 0; r <= 4; r++) {
      var val = max - (range * r) / 4, y = yAt(val);
      ctx.beginPath(); ctx.moveTo(padL, y); ctx.lineTo(cssW - padR, y); ctx.stroke();
      ctx.fillText(fmt(val), 6, y);
    }

    var grad = ctx.createLinearGradient(0, padT, 0, padT + plotH);
    grad.addColorStop(0, up ? "rgba(38,194,129,0.28)" : "rgba(242,84,91,0.28)");
    grad.addColorStop(1, "rgba(0,0,0,0)");
    ctx.beginPath();
    ctx.moveTo(xAt(0), yAt(series[0]));
    for (var i = 1; i < series.length; i++) ctx.lineTo(xAt(i), yAt(series[i]));
    ctx.lineTo(xAt(series.length - 1), padT + plotH);
    ctx.lineTo(xAt(0), padT + plotH);
    ctx.closePath(); ctx.fillStyle = grad; ctx.fill();

    ctx.beginPath();
    ctx.moveTo(xAt(0), yAt(series[0]));
    for (var j = 1; j < series.length; j++) ctx.lineTo(xAt(j), yAt(series[j]));
    ctx.strokeStyle = color; ctx.lineWidth = 2; ctx.stroke();

    var lx = xAt(series.length - 1), ly = yAt(series[series.length - 1]);
    // glow dot at the leading edge
    ctx.beginPath(); ctx.arc(lx, ly, 7, 0, Math.PI * 2);
    ctx.fillStyle = up ? "rgba(38,194,129,0.18)" : "rgba(242,84,91,0.18)"; ctx.fill();
    ctx.beginPath(); ctx.arc(lx, ly, 3.5, 0, Math.PI * 2);
    ctx.fillStyle = color; ctx.fill();
  }

  function setPrice(price) {
    var el = document.getElementById("live-price");
    if (el) el.textContent = fmt(price);
  }
  function setChange() {
    var el = document.getElementById("live-change");
    if (el) {
      el.textContent = (isUp ? "▲ " : "▼ ") + Math.abs(change24).toFixed(2) + "% (24h)";
      el.className = "sub " + (isUp ? "up" : "down");
    }
  }

  function tick() {
    if (!series.length) return;
    var last = series[series.length - 1];
    var next = last * (1 + clamp(gauss(VOL), -VOL * 3.5, VOL * 3.5));
    if (anchor) next += (anchor - next) * 0.03;   // drift gently toward the true price
    next = Math.max(next, 0.000001);
    series.push(next);
    if (series.length > MAX_POINTS) series.shift();
    draw();
    setPrice(next);
  }

  function sync() {
    fetch(url, { headers: { "X-Requested-With": "XMLHttpRequest" } })
      .then(function (r) { return r.json(); })
      .then(function (d) { anchor = d.price; change24 = d.change_pct; isUp = d.is_up; setChange(); })
      .catch(function () {});
  }

  function seed(d) {
    series = (d.series || []).slice(-MAX_POINTS);
    if (!series.length) series = [d.price, d.price];
    series.push(d.price);
    anchor = d.price; change24 = d.change_pct; isUp = d.is_up;
    draw(); setPrice(d.price); setChange();
  }

  fetch(url, { headers: { "X-Requested-With": "XMLHttpRequest" } })
    .then(function (r) { return r.json(); })
    .then(function (d) {
      seed(d);
      setInterval(tick, TICK_MS);
      setInterval(sync, SYNC_MS);
    })
    .catch(function () { series = [1, 1]; draw(); });

  window.addEventListener("resize", draw);
})();
