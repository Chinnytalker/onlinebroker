/* In-app markets page: instant client-side search + asset-class filter. */

(function () {
  "use strict";

  var body = document.getElementById("mkGrid");
  if (!body) return;

  var searchEl = document.getElementById("mkSearch");
  var chipsEl = document.getElementById("mkChips");
  var emptyEl = document.getElementById("mkEmpty");
  var countEl = document.getElementById("mkCount");
  var rows = Array.prototype.slice.call(body.querySelectorAll(".mk-row"));
  var query = "", activeClass = "all";

  function applyFilter() {
    var visible = 0;
    rows.forEach(function (row) {
      var okClass = activeClass === "all" || row.getAttribute("data-class") === activeClass;
      var okText = !query || (row.getAttribute("data-search") || "").indexOf(query) !== -1;
      var show = okClass && okText;
      row.hidden = !show;
      if (show) visible++;
    });
    if (emptyEl) emptyEl.hidden = visible !== 0;
    if (countEl) countEl.textContent = visible + " market" + (visible === 1 ? "" : "s");
  }

  if (searchEl) {
    searchEl.addEventListener("input", function () {
      query = this.value.trim().toLowerCase();
      applyFilter();
    });
  }
  if (chipsEl) {
    chipsEl.addEventListener("click", function (e) {
      var btn = e.target.closest(".seg");
      if (!btn) return;
      chipsEl.querySelectorAll(".seg").forEach(function (b) { b.classList.remove("active"); });
      btn.classList.add("active");
      activeClass = btn.getAttribute("data-class");
      applyFilter();
    });
  }
})();
