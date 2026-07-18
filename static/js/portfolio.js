/* Live-updating portfolio figures on the dashboard.
   Polls the portfolio feed and updates equity and P&L in place, with a
   subtle flash when a value changes. No external dependencies. */

(function () {
  "use strict";

  var root = document.getElementById("live-portfolio");
  if (!root) return;
  var url = root.getAttribute("data-url");

  function fmt(n) {
    return Number(n).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  }

  function setValue(id, value, opts) {
    var el = document.getElementById(id);
    if (!el) return;
    opts = opts || {};
    var prev = parseFloat(el.getAttribute("data-v") || "0");
    var text = fmt(value);
    if (opts.currency) text = opts.currency + " " + text;
    el.textContent = text;
    el.setAttribute("data-v", value);

    if (opts.signed) {
      el.classList.remove("up", "down");
      el.classList.add(value >= 0 ? "up" : "down");
    }
    if (prev !== value) {
      el.classList.remove("flash-up", "flash-down");
      void el.offsetWidth;
      el.classList.add(value > prev ? "flash-up" : "flash-down");
    }
  }

  function poll() {
    fetch(url, { headers: { "X-Requested-With": "XMLHttpRequest" } })
      .then(function (r) { return r.json(); })
      .then(function (d) {
        setValue("eq-equity", d.equity, { currency: d.currency });
        setValue("eq-cash", d.cash, { currency: d.currency });
        setValue("eq-holdings", d.holdings_value, { currency: d.currency });
        setValue("eq-unrealized", d.unrealized_pnl, { currency: d.currency, signed: true });
      })
      .catch(function () {});
  }

  poll();
  var timer = setInterval(poll, 8000);
  window.addEventListener("beforeunload", function () { clearInterval(timer); });
})();
