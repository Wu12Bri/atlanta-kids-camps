/**
 * Camp-week calendar helpers shared by camp pages, the invite page, My camp calendar,
 * and the signup Worker (imported; bundled by wrangler). No dates or hours are invented:
 * days are the weekdays inside a published session, and times are hours_start/hours_end
 * only when both are real HH:MM values.
 */
const HOURS_MISSING = "Hours not posted yet — check with the camp";
const NO_SPOTS = "Atlanta Kids Camps doesn’t hold spots — each family registers directly with the camp.";
const BY = ["SU", "MO", "TU", "WE", "TH", "FR", "SA"];
const ORDER = ["MO", "TU", "WE", "TH", "FR"];
const MONS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const WDNAME = { MO: "Mon", TU: "Tue", WE: "Wed", TH: "Thu", FR: "Fri" };
const VTIMEZONE = [
  "BEGIN:VTIMEZONE",
  "TZID:America/New_York",
  "X-LIC-LOCATION:America/New_York",
  "BEGIN:DAYLIGHT",
  "TZOFFSETFROM:-0500",
  "TZOFFSETTO:-0400",
  "TZNAME:EDT",
  "DTSTART:19700308T020000",
  "RRULE:FREQ=YEARLY;BYMONTH=3;BYDAY=2SU",
  "END:DAYLIGHT",
  "BEGIN:STANDARD",
  "TZOFFSETFROM:-0400",
  "TZOFFSETTO:-0500",
  "TZNAME:EST",
  "DTSTART:19701101T020000",
  "RRULE:FREQ=YEARLY;BYMONTH=11;BYDAY=1SU",
  "END:STANDARD",
  "END:VTIMEZONE",
];

function parseISO(iso) {
  const [y, m, d] = String(iso).split("-").map(Number);
  return new Date(Date.UTC(y, m - 1, d));
}
function isoOf(dt) {
  return dt.toISOString().slice(0, 10);
}
export function addIsoDays(iso, n) {
  const dt = parseISO(iso);
  dt.setUTCDate(dt.getUTCDate() + n);
  return isoOf(dt);
}
function isISO(s) {
  return typeof s === "string" && /^\d{4}-\d{2}-\d{2}$/.test(s);
}
export function validHours(t) {
  return typeof t === "string" && /^([01]\d|2[0-3]):[0-5]\d$/.test(t);
}
export function campHours(camp) {
  if (!camp || !validHours(camp.hours_start) || !validHours(camp.hours_end)) return null;
  if (camp.hours_start >= camp.hours_end) return null;
  return { start: camp.hours_start, end: camp.hours_end };
}
export function campDays(start, end) {
  if (!isISO(start) || !isISO(end) || end < start) return [];
  const out = [];
  let steps = 0;
  for (let d = start; d <= end; d = addIsoDays(d, 1)) {
    if (++steps > 800) return [];
    const wd = parseISO(d).getUTCDay();
    if (wd >= 1 && wd <= 5) out.push(d);
  }
  return out;
}
export function bydayList(days) {
  const set = new Set(days.map((d) => BY[parseISO(d).getUTCDay()]));
  return ORDER.filter((c) => set.has(c));
}
export function groupWeeks(days) {
  const weeks = [];
  for (const d of days) {
    const wd = parseISO(d).getUTCDay();
    const monday = addIsoDays(d, 1 - wd);
    const last = weeks[weeks.length - 1];
    if (!last || last.monday !== monday) weeks.push({ monday, start: d, end: d, days: [d] });
    else { last.end = d; last.days.push(d); }
  }
  return weeks.map((w) => ({
    start: w.start,
    end: w.end,
    days: w.days.slice(),
    byday: bydayList(w.days),
    year: Number(w.start.slice(0, 4)),
  }));
}
export function weeksForSessions(sessions) {
  const weeks = [];
  for (const se of sessions || []) {
    if (!se || !isISO(se.start) || !isISO(se.end)) continue;
    const years = new Set([se.start.slice(0, 4), se.end.slice(0, 4)]);
    for (const w of groupWeeks(campDays(se.start, se.end))) {
      if (years.has(String(w.year))) weeks.push(w);
    }
  }
  return weeks;
}
export function fmtTime(t) {
  const [hs, ms] = t.split(":");
  const h = Number(hs), m = Number(ms);
  const ap = h < 12 ? "am" : "pm";
  const h12 = h % 12 || 12;
  return h12 + (m ? ":" + String(m).padStart(2, "0") : "") + ap;
}
export function fmtRange(a, b) {
  const da = parseISO(a), db = parseISO(b);
  const ma = MONS[da.getUTCMonth()], mb = MONS[db.getUTCMonth()];
  if (a === b) return BYNAME(da) + " " + ma + " " + da.getUTCDate() + ", " + da.getUTCFullYear();
  if (da.getUTCMonth() === db.getUTCMonth() && da.getUTCFullYear() === db.getUTCFullYear())
    return ma + " " + da.getUTCDate() + "–" + db.getUTCDate() + ", " + da.getUTCFullYear();
  if (da.getUTCFullYear() === db.getUTCFullYear())
    return ma + " " + da.getUTCDate() + " – " + mb + " " + db.getUTCDate() + ", " + da.getUTCFullYear();
  return ma + " " + da.getUTCDate() + ", " + da.getUTCFullYear() + " – " + mb + " " + db.getUTCDate() + ", " + db.getUTCFullYear();
}
function BYNAME(dt) {
  return { SU: "Sun", MO: "Mon", TU: "Tue", WE: "Wed", TH: "Thu", FR: "Fri", SA: "Sat" }[BY[dt.getUTCDay()]];
}
export function daySpanLabel(days) {
  const names = bydayList(days).map((c) => WDNAME[c]);
  const span = names.length <= 1 ? (names[0] || "") : names[0] + "–" + names[names.length - 1];
  return fmtRange(days[0], days[days.length - 1]) + (span ? " · " + span : "");
}
export function hoursCaveat(camp, year) {
  const y = Number(camp && camp.hours_year);
  if (!y || !year || y >= Number(year)) return "";
  return "Hours shown were published for " + y + "; confirm " + year + " hours with the camp.";
}
export function eventDescription(camp, timed, firstDay) {
  const parts = [];
  if (timed) parts.push("Camp day " + camp.hours_start + "–" + camp.hours_end + " America/New_York.");
  else parts.push(HOURS_MISSING);
  const caveat = hoursCaveat(camp, firstDay ? Number(String(firstDay).slice(0, 4)) : null);
  if (caveat) parts.push(caveat);
  if (camp.last_checked) parts.push("Dates from the provider page, checked " + camp.last_checked + ".");
  parts.push("Confirm with the camp.");
  parts.push(NO_SPOTS);
  if (camp.source_url) parts.push("Official page: " + camp.source_url);
  return parts.join(" ");
}
function enc(s) {
  return encodeURIComponent(s);
}
export function googleUrl(camp, week) {
  const hours = campHours(camp);
  const days = week.days;
  const first = days[0].replace(/-/g, "");
  let dates, ctz = "";
  if (hours) {
    dates = first + "T" + hours.start.replace(":", "") + "00/" + first + "T" + hours.end.replace(":", "") + "00";
    ctz = "&ctz=America%2FNew_York";
  } else {
    dates = first + "/" + addIsoDays(days[0], 1).replace(/-/g, "");
  }
  let recur = "";
  if (days.length > 1) {
    recur = "&recur=" + enc("RRULE:FREQ=DAILY;BYDAY=" + bydayList(days).join(",") + ";COUNT=" + days.length);
  }
  return "https://calendar.google.com/calendar/render?action=TEMPLATE&text=" + enc(camp.name || "") +
    "&dates=" + dates + ctz + recur +
    "&details=" + enc(eventDescription(camp, !!hours, days[0])) +
    "&location=" + enc(camp.area || "");
}
export function icsEscape(s) {
  return String(s == null ? "" : s).replace(/\\/g, "\\\\").replace(/;/g, "\\;").replace(/,/g, "\\,").replace(/\r?\n/g, "\\n");
}
/** RFC 5545: content lines at most 75 octets, continuations begin with a space. Same rule as tools/signup-worker.js fold(). */
export function foldLine(line) {
  const enc = new TextEncoder(), out = [];
  let cur = "", n = 0;
  for (const ch of String(line)) {
    const b = enc.encode(ch).length;
    if (n + b > 75) { out.push(cur); cur = " "; n = 1; }
    cur += ch; n += b;
  }
  out.push(cur);
  return out.join("\r\n");
}
export function icsStamp(date = new Date()) {
  return date.toISOString().replace(/[-:]/g, "").replace(/\.\d{3}Z$/, "Z");
}
export function veventLines(ev, stamp) {
  const lines = ["BEGIN:VEVENT", "UID:" + ev.uid, "DTSTAMP:" + stamp];
  if (ev.kind === "span") {
    lines.push("DTSTART;VALUE=DATE:" + ev.start.replace(/-/g, ""));
    lines.push("DTEND;VALUE=DATE:" + addIsoDays(ev.end, 1).replace(/-/g, ""));
    lines.push("TRANSP:TRANSPARENT");
  } else {
    const days = ev.days;
    const first = days[0];
    const ymd = first.replace(/-/g, "");
    if (ev.hoursStart && ev.hoursEnd) {
      lines.push("DTSTART;TZID=America/New_York:" + ymd + "T" + ev.hoursStart.replace(":", "") + "00");
      lines.push("DTEND;TZID=America/New_York:" + ymd + "T" + ev.hoursEnd.replace(":", "") + "00");
    } else {
      lines.push("DTSTART;VALUE=DATE:" + ymd);
      lines.push("DTEND;VALUE=DATE:" + addIsoDays(first, 1).replace(/-/g, ""));
      lines.push("TRANSP:TRANSPARENT");
    }
    if (days.length > 1) lines.push("RRULE:FREQ=DAILY;BYDAY=" + bydayList(days).join(",") + ";COUNT=" + days.length);
  }
  lines.push("SUMMARY:" + icsEscape(ev.summary || "Camp"));
  if (ev.description) lines.push("DESCRIPTION:" + icsEscape(ev.description));
  if (ev.location) lines.push("LOCATION:" + icsEscape(ev.location));
  if (ev.url && /^https:\/\//.test(ev.url)) lines.push("URL:" + ev.url);
  lines.push("END:VEVENT");
  return lines;
}
export function renderIcs(events, opts = {}) {
  const stamp = opts.stamp || icsStamp();
  const lines = [
    "BEGIN:VCALENDAR",
    "VERSION:2.0",
    "PRODID:" + (opts.prodid || "-//Atlanta Kids Camps//Camp week//EN"),
    "CALSCALE:GREGORIAN",
    "METHOD:PUBLISH",
  ];
  if (opts.calname) lines.push("X-WR-CALNAME:" + opts.calname);
  const timed = events.some((e) => e.kind !== "span" && e.hoursStart && e.hoursEnd);
  if (timed) {
    lines.push("X-WR-TIMEZONE:America/New_York");
    lines.push(...VTIMEZONE);
  }
  if (opts.refresh) lines.push("REFRESH-INTERVAL;VALUE=DURATION:PT12H", "X-PUBLISHED-TTL:PT12H");
  for (const ev of events) lines.push(...veventLines(ev, stamp));
  lines.push("END:VCALENDAR");
  return lines.map(foldLine).join("\r\n") + "\r\n";
}
export function sessionEvents(camp, uidPrefix) {
  const hours = campHours(camp);
  const out = [];
  for (const se of camp.sessions || []) {
    const days = campDays(se.start, se.end);
    if (!days.length) continue;
    out.push({
      kind: "days",
      uid: uidPrefix + "-" + se.start + "@atlantakidscamps.com",
      summary: camp.name,
      description: eventDescription(camp, !!hours, days[0]),
      location: camp.area || "",
      url: camp.source_url || "",
      days,
      hoursStart: hours ? hours.start : null,
      hoursEnd: hours ? hours.end : null,
    });
  }
  return out;
}
export function eventForWeek(camp, week) {
  const hours = campHours(camp);
  const slug = String(camp.slug || "camp").replace(/[^a-z0-9-]/gi, "").slice(0, 80) || "camp";
  return {
    kind: "days",
    uid: "week-" + slug + "-" + week.start + "@atlantakidscamps.com",
    summary: camp.name,
    description: eventDescription(camp, !!hours, week.days[0]),
    location: camp.area || "",
    url: camp.source_url || "",
    days: week.days,
    hoursStart: hours ? hours.start : null,
    hoursEnd: hours ? hours.end : null,
  };
}
export function allDaySpan(fields) {
  return {
    kind: "span",
    uid: fields.uid,
    summary: fields.summary,
    description: fields.description || "",
    location: fields.location || "",
    url: fields.url || "",
    start: fields.start,
    end: fields.end || fields.start,
  };
}
export function apiBase() {
  const cfg = (typeof window !== "undefined" && window.SITE_CONFIG) || {};
  let base = String(cfg.signupEndpoint || "").replace(/\/$/, "");
  try {
    const host = location.hostname;
    if ((host === "localhost" || host === "127.0.0.1")) {
      const o = localStorage.getItem("akc_api_override") || "";
      if (/^https?:\/\/(localhost|127\.0\.0\.1)(:\d+)?$/.test(o)) base = o.replace(/\/$/, "");
    }
  } catch (e) { /* private mode */ }
  return base;
}
function todayIso() {
  const d = new Date();
  return d.getFullYear() + "-" + String(d.getMonth() + 1).padStart(2, "0") + "-" + String(d.getDate()).padStart(2, "0");
}
function dl(filename, text) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([text], { type: "text/calendar" }));
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 500);
}
function bootCampPage() {
  const dataEl = document.getElementById("week-data");
  const section = document.getElementById("week-cal");
  if (!dataEl || !section) return;
  let camp;
  try { camp = JSON.parse(dataEl.textContent); } catch (e) { return; }
  const today = todayIso();
  camp.weeks = (camp.weeks || []).filter((w) => w.end >= today && w.days && w.days.length);
  const sel = document.getElementById("week-pick");
  const tools = section.querySelector(".week-tools");
  const stat = section.querySelector(".week-static");
  if (!camp.weeks.length) {
    if (tools) tools.hidden = true;
    return;
  }
  if (stat) stat.hidden = true;
  if (tools) tools.hidden = false;
  if (sel) {
    sel.innerHTML = "";
    camp.weeks.forEach((w) => {
      const o = document.createElement("option");
      o.value = w.start;
      o.textContent = daySpanLabel(w.days);
      sel.appendChild(o);
    });
  }
  const gcal = document.getElementById("week-gcal");
  function current() { return camp.weeks.find((w) => w.start === (sel && sel.value)) || camp.weeks[0]; }
  function sync() {
    const w = current();
    if (gcal && w) gcal.href = googleUrl(camp, w);
  }
  if (sel) sel.addEventListener("change", sync);
  sync();
  const icsBtn = document.getElementById("week-ics");
  if (icsBtn) icsBtn.addEventListener("click", () => {
    const w = current();
    if (!w) return;
    const ev = eventForWeek(camp, w);
    dl((camp.slug || "camp") + "-" + w.start + ".ics", renderIcs([ev], { calname: camp.name }));
  });
  const form = document.getElementById("invite-form");
  const inviteBtn = document.getElementById("week-invite");
  const out = document.getElementById("invite-out");
  const err = document.getElementById("inv-err");
  if (inviteBtn && form) inviteBtn.addEventListener("click", () => { form.hidden = false; const n = document.getElementById("inv-name"); if (n) n.focus(); });
  if (form) form.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (err) err.textContent = "";
    const w = current();
    const name = (document.getElementById("inv-name").value || "").trim();
    const note = (document.getElementById("inv-note").value || "").trim();
    const honey = (document.getElementById("inv-honey") || {}).value || "";
    if (!name) { if (err) err.textContent = "Add a first name or nickname."; return; }
    const base = apiBase();
    if (!base) { if (err) err.textContent = "Invite links aren’t available yet."; return; }
    const headers = { "Content-Type": "application/json", Accept: "application/json" };
    try { const s = localStorage.getItem("akc_session"); if (s) headers.Authorization = "Bearer " + s; } catch (e2) {}
    const btn = form.querySelector("button[type=submit]");
    if (btn) btn.disabled = true;
    try {
      const r = await fetch(base + "/invites", {
        method: "POST", headers, credentials: "omit",
        body: JSON.stringify({ camp_slug: camp.slug, week_start: w.start, organizer_name: name, note, _honey: honey }),
      });
      const j = await r.json().catch(() => ({}));
      if (!r.ok || !j.url) { if (err) err.textContent = j.error || "Couldn’t create the invite. Try again."; return; }
      showInviteResult(out, j);
      form.hidden = true;
    } catch (e3) {
      if (err) err.textContent = "Couldn’t reach the invite service. Try again.";
    } finally { if (btn) btn.disabled = false; }
  });
}
function showInviteResult(out, j) {
  if (!out) return;
  out.hidden = false;
  out.replaceChildren();
  const p = document.createElement("p");
  p.textContent = "Share this link yourself. We don’t email anyone.";
  out.appendChild(p);
  addLinkRow(out, "Invite link", j.url, true);
  const warn = document.createElement("p");
  warn.className = "small";
  warn.textContent = "Save this private manage link. It’s the only way to see who’s in, remove someone, or close the invite. Don’t share it with the group.";
  out.appendChild(warn);
  addLinkRow(out, "Private manage link", j.manage_url, false);
  if (j.expires_on) {
    const ex = document.createElement("p");
    ex.className = "small";
    ex.textContent = "The invite expires on " + j.expires_on + " (30 days after the camp week ends).";
    out.appendChild(ex);
  }
}
function addLinkRow(out, label, url, share) {
  const lab = document.createElement("label");
  lab.textContent = label;
  const input = document.createElement("input");
  input.readOnly = true;
  input.value = url;
  input.addEventListener("focus", () => input.select());
  const row = document.createElement("div");
  row.className = "card-actions";
  const copy = document.createElement("button");
  copy.type = "button";
  copy.className = "btn sm ghost";
  copy.textContent = "Copy link";
  copy.addEventListener("click", () => {
    const done = () => { copy.textContent = "Copied"; setTimeout(() => { copy.textContent = "Copy link"; }, 1500); };
    if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(url).then(done, () => { input.select(); done(); });
    else { input.select(); document.execCommand("copy"); done(); }
  });
  row.append(copy);
  if (share) {
    const sh = document.createElement("button");
    sh.type = "button";
    sh.className = "btn sm ghost";
    sh.textContent = "Share";
    sh.addEventListener("click", async () => {
      if (navigator.share) {
        try { await navigator.share({ title: "Camp week", text: "Want to do this camp week together?", url }); return; } catch (e) { if (e && e.name === "AbortError") return; }
      }
      copy.click();
    });
    const sms = document.createElement("a");
    sms.className = "btn sm ghost";
    sms.textContent = "Text the link";
    sms.href = "sms:?&body=" + encodeURIComponent("Want to do this camp week together? " + url);
    row.append(sh, sms);
  }
  out.append(lab, input, row);
}

const api = {
  HOURS_MISSING, NO_SPOTS, addIsoDays, validHours, campHours, campDays, bydayList, groupWeeks, weeksForSessions,
  fmtTime, fmtRange, daySpanLabel, hoursCaveat, eventDescription, googleUrl, icsEscape, foldLine, icsStamp,
  veventLines, renderIcs, sessionEvents, eventForWeek, allDaySpan, apiBase, VTIMEZONE,
};
if (typeof window !== "undefined") {
  window.AKCCal = api;
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", bootCampPage);
  else bootCampPage();
}
export { HOURS_MISSING, NO_SPOTS, VTIMEZONE };
