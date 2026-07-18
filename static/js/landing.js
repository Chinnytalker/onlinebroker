/* Meridian Capital Markets — landing page interactions.
   1) Live market data (ticker, hero preview, markets grid) via one feed.
   2) Count-up stats and scroll reveals.
   3) Mobile navigation menu. No external dependencies. */

(function () {
  "use strict";

  function fmt(n) {
    var d = n >= 1000 ? 2 : (n >= 1 ? 2 : 4);
    return Number(n).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: d });
  }
  function gauss(s) { var u = 1 - Math.random(), v = Math.random(); return s * Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * v); }

  /* ---------------- Live streaming hero chart ---------------- */
  var heroChart = (function () {
    var canvas = document.getElementById("heroChart");
    if (!canvas) return null;
    var symbol = canvas.getAttribute("data-symbol");
    var series = [];
    try { series = JSON.parse(document.getElementById("heroSeries").textContent).map(Number); } catch (e) { series = []; }
    if (series.length < 2) series = [1, 1];
    var anchor = series[series.length - 1];
    var MAX = 60, VOL = 0.0016;

    function draw() {
      var dpr = window.devicePixelRatio || 1, w = canvas.clientWidth || 480, h = canvas.clientHeight || 118;
      canvas.width = w * dpr; canvas.height = h * dpr;
      var ctx = canvas.getContext("2d"); ctx.setTransform(dpr, 0, 0, dpr, 0, 0); ctx.clearRect(0, 0, w, h);
      var min = Math.min.apply(null, series), max = Math.max.apply(null, series); if (min === max) { min -= 1; max += 1; }
      var up = series[series.length - 1] >= series[0], color = up ? "#2ecf8f" : "#f2545b";
      var xAt = function (i) { return (i / (series.length - 1)) * w; };
      var yAt = function (v) { return 8 + (1 - (v - min) / (max - min)) * (h - 16); };
      var g = ctx.createLinearGradient(0, 0, 0, h);
      g.addColorStop(0, up ? "rgba(46,207,143,0.34)" : "rgba(242,84,91,0.34)"); g.addColorStop(1, "rgba(0,0,0,0)");
      ctx.beginPath(); ctx.moveTo(xAt(0), yAt(series[0]));
      for (var i = 1; i < series.length; i++) ctx.lineTo(xAt(i), yAt(series[i]));
      ctx.lineTo(w, h); ctx.lineTo(0, h); ctx.closePath(); ctx.fillStyle = g; ctx.fill();
      ctx.beginPath(); ctx.moveTo(xAt(0), yAt(series[0]));
      for (var j = 1; j < series.length; j++) ctx.lineTo(xAt(j), yAt(series[j]));
      ctx.strokeStyle = color; ctx.lineWidth = 2; ctx.stroke();
      var lx = xAt(series.length - 1), ly = yAt(series[series.length - 1]);
      ctx.beginPath(); ctx.arc(lx, ly, 3, 0, Math.PI * 2); ctx.fillStyle = color; ctx.fill();
    }
    function tick() {
      var last = series[series.length - 1] || anchor;
      var next = last * (1 + Math.max(-VOL * 3, Math.min(VOL * 3, gauss(VOL))));
      next += (anchor - next) * 0.03; next = Math.max(next, 0.000001);
      series.push(next); if (series.length > MAX) series.shift(); draw();
    }
    draw(); setInterval(tick, 1000); window.addEventListener("resize", draw);
    return { symbol: symbol, setAnchor: function (p) { anchor = p; } };
  })();

  /* ---------------- Live market data ---------------- */
  var ticker = document.getElementById("ticker");
  var feedUrl = ticker ? ticker.getAttribute("data-url") : null;

  // Seamless marquee: duplicate the ticker items once.
  if (ticker) {
    var track = ticker.querySelector(".ticker-track");
    if (track) track.innerHTML += track.innerHTML;
  }

  function applyFeed(items) {
    items.forEach(function (it) {
      if (heroChart && it.symbol === heroChart.symbol) heroChart.setAnchor(it.price);
      var esc = (window.CSS && CSS.escape) ? CSS.escape(it.symbol) : it.symbol.replace(/"/g, '\\"');

      document.querySelectorAll('.js-price[data-symbol="' + esc + '"]').forEach(function (el) {
        var prev = parseFloat(el.getAttribute("data-v") || "0");
        el.textContent = fmt(it.price);
        el.setAttribute("data-v", it.price);
        if (prev && it.price !== prev) {
          el.classList.remove("flash-up", "flash-down");
          void el.offsetWidth;
          el.classList.add(it.price > prev ? "flash-up" : "flash-down");
        }
      });

      document.querySelectorAll('.js-change[data-symbol="' + esc + '"]').forEach(function (el) {
        el.textContent = (it.is_up ? "▲" : "▼") + Math.abs(it.change_pct).toFixed(2) + "%";
        el.classList.remove("up", "down");
        el.classList.add(it.is_up ? "up" : "down");
      });
    });
  }

  function poll() {
    if (!feedUrl) return;
    fetch(feedUrl, { headers: { "X-Requested-With": "XMLHttpRequest" } })
      .then(function (r) { return r.json(); })
      .then(function (d) { if (d && d.instruments) applyFeed(d.instruments); })
      .catch(function () {});
  }
  if (feedUrl) { poll(); setInterval(poll, 8000); }

  /* ---------------- Count-up stats ---------------- */
  function countUp(el) {
    var target = parseFloat(el.getAttribute("data-count"));
    var suffix = el.getAttribute("data-suffix") || "";
    var dur = 1100, start = null;
    function step(ts) {
      if (!start) start = ts;
      var p = Math.min((ts - start) / dur, 1);
      var eased = 1 - Math.pow(1 - p, 3);
      el.textContent = Math.round(target * eased) + suffix;
      if (p < 1) requestAnimationFrame(step);
    }
    requestAnimationFrame(step);
  }

  /* ---------------- Scroll reveal + counters ---------------- */
  var reveals = document.querySelectorAll(".reveal");
  var counters = document.querySelectorAll("[data-count]");
  if ("IntersectionObserver" in window) {
    var ro = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) {
        if (e.isIntersecting) { e.target.classList.add("in"); ro.unobserve(e.target); }
      });
    }, { threshold: 0.12 });
    reveals.forEach(function (el) { ro.observe(el); });

    var co = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) {
        if (e.isIntersecting) { countUp(e.target); co.unobserve(e.target); }
      });
    }, { threshold: 0.5 });
    counters.forEach(function (el) { co.observe(el); });
  } else {
    reveals.forEach(function (el) { el.classList.add("in"); });
    counters.forEach(countUp);
  }

  /* ---------------- Markets search + filter ---------------- */
  var grid = document.getElementById("mkGrid");
  if (grid) {
    var searchEl = document.getElementById("mkSearch");
    var chipsEl = document.getElementById("mkChips");
    var emptyEl = document.getElementById("mkEmpty");
    var cards = Array.prototype.slice.call(grid.querySelectorAll(".mk-card"));
    var query = "", activeClass = "all";

    function applyFilter() {
      var visible = 0;
      cards.forEach(function (card) {
        var okClass = activeClass === "all" || card.getAttribute("data-class") === activeClass;
        var okText = !query || (card.getAttribute("data-search") || "").indexOf(query) !== -1;
        var show = okClass && okText;
        card.classList.toggle("hide", !show);
        if (show) visible++;
      });
      if (emptyEl) emptyEl.hidden = visible !== 0;
    }

    if (searchEl) {
      searchEl.addEventListener("input", function () {
        query = this.value.trim().toLowerCase();
        applyFilter();
      });
    }
    if (chipsEl) {
      chipsEl.addEventListener("click", function (e) {
        var btn = e.target.closest(".mk-chip");
        if (!btn) return;
        chipsEl.querySelectorAll(".mk-chip").forEach(function (b) { b.classList.remove("active"); });
        btn.classList.add("active");
        activeClass = btn.getAttribute("data-class");
        applyFilter();
      });
    }
  }

  /* ---------------- Scroll progress + back to top ---------------- */
  var progress = document.getElementById("scrollProgress");
  var toTop = document.getElementById("toTop");
  function onScroll() {
    var st = window.pageYOffset || document.documentElement.scrollTop;
    var h = document.documentElement.scrollHeight - document.documentElement.clientHeight;
    if (progress) progress.style.width = (h > 0 ? (st / h) * 100 : 0) + "%";
    if (toTop) toTop.classList.toggle("show", st > 600);
  }
  window.addEventListener("scroll", onScroll, { passive: true });
  onScroll();
  if (toTop) toTop.addEventListener("click", function () { window.scrollTo({ top: 0, behavior: "smooth" }); });

  /* ---------------- Mobile menu ---------------- */
  var toggle = document.getElementById("navToggle");
  var links = document.getElementById("navLinks");
  if (toggle && links) {
    toggle.addEventListener("click", function () {
      links.classList.toggle("open");
      toggle.classList.toggle("active");
    });
    links.querySelectorAll("a").forEach(function (a) {
      a.addEventListener("click", function () { links.classList.remove("open"); toggle.classList.remove("active"); });
    });
  }
})();
