/* Floating support chat widget. Polls the thread, shows staff replies with an
   unread badge, and posts trader messages. No external dependencies. */

(function () {
  "use strict";

  var root = document.getElementById("supportWidget");
  if (!root) return;

  var threadUrl = root.getAttribute("data-thread-url");
  var sendUrl = root.getAttribute("data-send-url");
  var csrfEl = root.querySelector('input[name="csrfmiddlewaretoken"]');
  var csrf = csrfEl ? csrfEl.value : "";

  var launcher = document.getElementById("supportLauncher");
  var launcherIc = launcher ? launcher.querySelector(".support-ic") : null;
  var panel = document.getElementById("supportPanel");
  var closeBtn = document.getElementById("supportClose");
  var messagesEl = document.getElementById("supportMessages");
  var form = document.getElementById("supportForm");
  var input = document.getElementById("supportInput");
  var badge = document.getElementById("supportBadge");

  var open = false;

  function esc(s) {
    return String(s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }

  function render(list) {
    if (!list.length) {
      messagesEl.innerHTML = '<div class="support-empty">👋 Hi! How can we help? Send us a message.</div>';
      return;
    }
    messagesEl.innerHTML = list.map(function (m) {
      return '<div class="support-msg ' + (m.staff ? "staff" : "user") + '">' +
             '<div class="support-bubble">' + esc(m.body) + "</div>" +
             '<div class="support-meta">' + esc(m.at) + "</div></div>";
    }).join("");
    messagesEl.scrollTop = messagesEl.scrollHeight;
  }

  function setBadge(n) {
    if (n > 0) { badge.textContent = n > 9 ? "9+" : n; badge.hidden = false; }
    else { badge.hidden = true; }
  }

  function fetchThread(markSeen) {
    var url = threadUrl + (markSeen ? "?seen=1" : "");
    fetch(url, { headers: { "X-Requested-With": "XMLHttpRequest" }, credentials: "same-origin" })
      .then(function (r) { return r.json(); })
      .then(function (d) {
        if (open) render(d.messages);
        setBadge(markSeen ? 0 : d.unread);
      })
      .catch(function () {});
  }

  function openPanel() {
    open = true;
    panel.hidden = false;
    launcher.classList.add("active");
    if (launcherIc) launcherIc.textContent = "✕";
    fetchThread(true);
    setTimeout(function () { input.focus(); }, 60);
  }
  function closePanel() {
    open = false;
    panel.hidden = true;
    launcher.classList.remove("active");
    if (launcherIc) launcherIc.textContent = "💬";
  }

  launcher.addEventListener("click", function () { if (open) { closePanel(); } else { openPanel(); } });
  closeBtn.addEventListener("click", function (e) { e.stopPropagation(); closePanel(); });
  document.addEventListener("keydown", function (e) { if (e.key === "Escape" && open) closePanel(); });

  form.addEventListener("submit", function (e) {
    e.preventDefault();
    var body = input.value.trim();
    if (!body) return;
    input.value = "";
    var data = new URLSearchParams(); data.append("body", body);
    fetch(sendUrl, {
      method: "POST",
      headers: { "X-CSRFToken": csrf, "Content-Type": "application/x-www-form-urlencoded", "X-Requested-With": "XMLHttpRequest" },
      credentials: "same-origin",
      body: data.toString(),
    })
      .then(function (r) { return r.json(); })
      .then(function () { fetchThread(true); })
      .catch(function () {});
  });

  // Initial unread check, then poll.
  fetchThread(false);
  setInterval(function () { fetchThread(open); }, 6000);
})();
