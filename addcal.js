/* Add to your calendar — pick a published week or custom dates.
   Signed in: POST /me/calendar. Signed out: stash the pick and ask for a passwordless email. */
(function () {
  "use strict";
  var PENDING = "akc_pending_calendar";
  var SESSION = "akc_session";
  var SPOTS = "We don’t hold spots — register directly with the camp.";
  var campsPromise = null;

  function esc(s) {
    return String(s == null ? "" : s).replace(/[&<>"]/g, function (m) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[m];
    });
  }
  function isoAdd(iso, n) {
    var p = iso.split("-").map(Number);
    var d = new Date(Date.UTC(p[0], p[1] - 1, p[2]));
    d.setUTCDate(d.getUTCDate() + n);
    return d.toISOString().slice(0, 10);
  }
  function weeksOf(sessions) {
    var weeks = [], se, d, n, wd, monday, cur;
    for (var i = 0; i < (sessions || []).length; i++) {
      se = sessions[i];
      if (!se || !/^\d{4}-\d{2}-\d{2}$/.test(se.start) || !/^\d{4}-\d{2}-\d{2}$/.test(se.end) || se.end < se.start) continue;
      cur = null;
      for (d = se.start, n = 0; d <= se.end && n < 800; d = isoAdd(d, 1), n++) {
        wd = new Date(d + "T00:00:00Z").getUTCDay();
        if (wd === 0 || wd === 6) continue;
        monday = isoAdd(d, 1 - wd);
        if (!cur || cur.monday !== monday) {
          if (cur) weeks.push(cur);
          cur = { monday: monday, start: d, end: d };
        } else cur.end = d;
      }
      if (cur) weeks.push(cur);
    }
    return weeks;
  }
  function labelWeek(w) {
    var names = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];
    var mons = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
    function p(iso) { var x = iso.split("-").map(Number); return new Date(Date.UTC(x[0], x[1] - 1, x[2])); }
    var a = p(w.start), b = p(w.end);
    var span = names[a.getUTCDay()] + (w.start === w.end ? "" : "–" + names[b.getUTCDay()]);
    var dates = a.getUTCMonth() === b.getUTCMonth()
      ? mons[a.getUTCMonth()] + " " + a.getUTCDate() + (w.start === w.end ? "" : "–" + b.getUTCDate()) + ", " + a.getUTCFullYear()
      : mons[a.getUTCMonth()] + " " + a.getUTCDate() + " – " + mons[b.getUTCMonth()] + " " + b.getUTCDate() + ", " + a.getUTCFullYear();
    return dates + " · " + span;
  }
  function apiBase() {
    var cfg = window.SITE_CONFIG || {};
    return String(cfg.signupEndpoint || "").replace(/\/$/, "");
  }
  function session() { try { return localStorage.getItem(SESSION); } catch (e) { return null; } }
  function loadCamps() {
    if (window.CAMPS && window.CAMPS.length) return Promise.resolve(window.CAMPS);
    if (!campsPromise) {
      campsPromise = fetch("/data.json", { credentials: "omit" }).then(function (r) { return r.json(); }).then(function (d) { return d.camps || []; });
    }
    return campsPromise;
  }
  function dlg() {
    var el = document.getElementById("addcal-dlg");
    if (el) return el;
    el = document.createElement("dialog");
    el.id = "addcal-dlg";
    el.className = "dlg addcal-dlg";
    el.innerHTML = '<form id="addcal-form">' +
      '<div class="dlg-head"><h2 id="addcal-title">Pick a date</h2><button type="button" class="x" id="addcal-x" aria-label="Close">×</button></div>' +
      '<p id="addcal-name" class="small"></p>' +
      '<div id="addcal-weeks" class="addcal-weeks"></div>' +
      '<fieldset id="addcal-custom"><legend>Make custom</legend>' +
      '<label for="addcal-start">Start date</label><input id="addcal-start" type="date" required>' +
      '<label for="addcal-end">End date <span class="small">(optional)</span></label><input id="addcal-end" type="date">' +
      '<label for="addcal-note">Short note <span class="small">(optional)</span></label><input id="addcal-note" type="text" maxlength="80" placeholder="e.g. Grandma’s week">' +
      '<button class="btn sm" id="addcal-custom-save" type="submit">Save these dates</button></fieldset>' +
      '<div id="addcal-signin" hidden><p><strong>Enter your email to save this to your camp calendar — no password needed</strong></p>' +
      '<label for="addcal-email">Email</label><input id="addcal-email" type="email" autocomplete="email" placeholder="you@example.com">' +
      '<button class="btn sm" id="addcal-send" type="button">Email me a sign-in link</button>' +
      '<p id="addcal-sent" class="small" role="status"></p>' +
      '<p class="notice">We don’t hold spots — register directly with the camp.</p></div>' +
      '<p class="notice" id="addcal-spots"></p><p id="addcal-msg" class="small" role="status"></p></form>';
    document.body.appendChild(el);
    el.querySelector("#addcal-spots").textContent = SPOTS;
    el.querySelector("#addcal-x").addEventListener("click", function () { el.close(); });
    el.addEventListener("click", function (e) { if (e.target === el) el.close(); });
    el.querySelector("#addcal-form").addEventListener("submit", function (e) {
      e.preventDefault();
      var st = el._camp;
      if (!st) return;
      var start = el.querySelector("#addcal-start").value;
      var end = el.querySelector("#addcal-end").value;
      var note = el.querySelector("#addcal-note").value.trim();
      if (!start) { el.querySelector("#addcal-msg").textContent = "Pick a start date."; return; }
      if (end && end < start) { el.querySelector("#addcal-msg").textContent = "End date is before the start date."; return; }
      var kind = st.item_type || "camp";
      choose(el, { item_type: kind, handoff: st.handoff || kind, camp_slug: kind === "camp" ? st.slug : "", camp: st.name, title: st.name, start_date: start, end_date: end || start, label: note, source: "custom" });
    });
    el.querySelector("#addcal-send").addEventListener("click", function () {
      var email = el.querySelector("#addcal-email").value.trim();
      var sent = el.querySelector("#addcal-sent");
      if (!/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(email)) { sent.textContent = "Enter a valid email address."; return; }
      try { localStorage.setItem(PENDING, JSON.stringify(el._pending)); } catch (e) {}
      var base = apiBase();
      if (!/^https:/.test(base)) { sent.textContent = "Sign-in isn’t available in this preview. Your date is saved in this browser."; return; }
      el.querySelector("#addcal-send").disabled = true;
      sent.textContent = "Sending…";
      fetch(base + "/auth/request", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ email: email }), credentials: "omit" })
        .then(function (r) { return r.json().catch(function () { return {}; }); })
        .then(function (j) {
          el.querySelector("#addcal-send").disabled = false;
          sent.textContent = j.success ? "Check your email and open the sign-in link on this device. We’ll add this date after you sign in." : (j.error || "Couldn’t send the link.");
        })
        .catch(function () { el.querySelector("#addcal-send").disabled = false; sent.textContent = "Couldn’t reach the sign-in service."; });
    });
    return el;
  }
  function choose(el, item) {
    el._pending = item;
    el.querySelector("#addcal-msg").textContent = "";
    var s = session(), base = apiBase();
    if (s && /^https:/.test(base)) {
      el.querySelector("#addcal-msg").textContent = "Saving…";
      fetch(base + "/me/calendar", { method: "POST", headers: { "Content-Type": "application/json", Authorization: "Bearer " + s }, body: JSON.stringify(item), credentials: "omit" })
        .then(function (r) { return r.json().catch(function () { return {}; }).then(function (j) { j._s = r.status; return j; }); })
        .then(function (j) {
          if (j._s === 401) { try { localStorage.removeItem(SESSION); } catch (e) {} showSignin(el); return; }
          if (j.email || j.calendar) { el.querySelector("#addcal-msg").textContent = "Saved to your camp calendar."; el.querySelector("#addcal-signin").hidden = true; return; }
          el.querySelector("#addcal-msg").textContent = j.error || "Couldn’t save.";
        })
        .catch(function () { el.querySelector("#addcal-msg").textContent = "Couldn’t reach your calendar."; });
      return;
    }
    showSignin(el);
  }
  function showSignin(el) {
    var box = el.querySelector("#addcal-signin");
    box.hidden = false;
    el.querySelector("#addcal-sent").textContent = "";
    if (box.scrollIntoView) box.scrollIntoView({ block: "nearest" });
    var email = el.querySelector("#addcal-email");
    if (email) email.focus();
  }
  function openFor(camp) {
    var el = dlg();
    el._camp = camp;
    el._pending = null;
    el.querySelector("#addcal-name").textContent = camp.name;
    el.querySelector("#addcal-title").textContent = "Pick a date";
    el.querySelector("#addcal-signin").hidden = true;
    el.querySelector("#addcal-msg").textContent = "";
    el.querySelector("#addcal-sent").textContent = "";
    el.querySelector("#addcal-start").value = "";
    el.querySelector("#addcal-end").value = "";
    el.querySelector("#addcal-note").value = "";
    el.querySelector("#addcal-note").placeholder = (camp.item_type === "party") ? "e.g. 2pm, backyard" : "e.g. Grandma’s week";
    var kind = camp.item_type || "camp";
    var box = el.querySelector("#addcal-weeks");
    var weeks = [];
    if (kind === "event" && camp.start) weeks = [{ start: camp.start, end: camp.end || camp.start }];
    else if (kind === "camp") weeks = weeksOf(camp.sessions);
    el.querySelector("#addcal-spots").textContent = kind === "camp" ? SPOTS : "We don’t email anyone, and we don’t hold spots.";
    if (camp.start) {
      el.querySelector("#addcal-start").value = camp.start;
      el.querySelector("#addcal-end").value = camp.end && camp.end !== camp.start ? camp.end : "";
    }
    box.innerHTML = weeks.length ? weeks.map(function (w, i) {
      return '<button type="button" class="btn ghost sm addcal-week" data-i="' + i + '">' + esc(labelWeek(w)) + "</button>";
    }).join("") : (kind === "party" ? '<p class="small">Pick the party date below.</p>' : '<p class="small">2027 weeks aren’t posted yet. Use Make custom.</p>');
    [].forEach.call(box.querySelectorAll(".addcal-week"), function (b) {
      b.addEventListener("click", function () {
        var w = weeks[+b.getAttribute("data-i")];
        var source = kind === "camp" ? "week" : "custom";
        choose(el, { item_type: kind, handoff: camp.handoff || kind, camp_slug: kind === "camp" ? camp.slug : "", camp: camp.name, title: camp.name, start_date: w.start, end_date: w.end, label: "", source: source });
      });
    });
    if (typeof el.showModal === "function") el.showModal();
    else el.setAttribute("open", "");
  }
  document.addEventListener("click", function (e) {
    var b = e.target.closest && e.target.closest(".add-cal");
    if (!b) return;
    e.preventDefault();
    var slug = b.getAttribute("data-slug") || "";
    var name = b.getAttribute("data-camp") || "Camp";
    var kind = b.getAttribute("data-kind") || "camp";
    if (kind === "event" || kind === "party") {
      openFor({ name: name, slug: slug, item_type: kind, handoff: kind, start: b.getAttribute("data-start") || "", end: b.getAttribute("data-end") || "", sessions: null });
      return;
    }
    loadCamps().then(function (list) {
      var camp = null;
      for (var i = 0; i < list.length; i++) if (list[i].slug === slug || list[i].name === name) { camp = list[i]; break; }
      openFor(camp || { name: name, slug: slug, sessions: null });
    }).catch(function () { openFor({ name: name, slug: slug, sessions: null }); });
  });
})();
