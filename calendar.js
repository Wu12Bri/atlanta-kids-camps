/**
 * Camp-week calendar helpers for camp pages and My camp calendar (static asset).
 * No dates or hours are invented: days are the weekdays inside a published session,
 * and times are hours_start/hours_end only when both are real HH:MM values.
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
export function inviteUrl(slug, weekStart) {
  const q = new URLSearchParams();
  if (slug) q.set("camp", slug);
  if (weekStart && /^\d{4}-\d{2}-\d{2}$/.test(weekStart)) q.set("week", weekStart);
  const s = q.toString();
  return s ? "/invite/new?" + s : "/invite/new";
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
// ☆ Save on a camp page: carry the week chosen in #week-pick along in the save link
// (/calendar?save=<slug>&name=...&dates=...&week=YYYY-MM-DD) so it survives sign-in.
function pickedWeek() {
  const sel = document.getElementById("week-pick");
  const tools = sel && sel.closest(".week-tools");
  if (!sel || (tools && tools.hidden)) return "";
  return /^\d{4}-\d{2}-\d{2}$/.test(sel.value || "") ? sel.value : "";
}
function withWeek(href, week) {
  try {
    const u = new URL(href, location.origin);
    if (u.pathname.replace(/\/$/, "") !== "/calendar" || !u.searchParams.has("save")) return href;
    if (week) u.searchParams.set("week", week);
    else u.searchParams.delete("week");
    return u.pathname + u.search;
  } catch (e) { return href; }
}
function syncSaveWeek() {
  const week = pickedWeek();
  document.querySelectorAll("a.save-camp").forEach((a) => {
    if (!a.hasAttribute("data-href0")) a.setAttribute("data-href0", a.getAttribute("href") || "");
    a.setAttribute("href", withWeek(a.getAttribute("data-href0"), week));
  });
}
function bootSaveWeek() {
  if (!document.querySelector("a.save-camp")) return;
  const sel = document.getElementById("week-pick");
  if (sel) sel.addEventListener("change", syncSaveWeek);
  syncSaveWeek();
  // Capture phase runs before app.js's own Save handler. With a week chosen, handle the save here so the
  // week is kept: signed in -> POST /api/saved with the week, then open My Calendar; signed out -> the save link (with &week=).
  document.addEventListener("click", (e) => {
    const b = e.target.closest && e.target.closest("a.save-camp");
    if (!b) return;
    syncSaveWeek();
    const week = pickedWeek();
    if (!week) return;
    e.preventDefault();
    e.stopImmediatePropagation();
    const href = b.getAttribute("href") || "";
    const slug = b.getAttribute("data-slug") || "";
    const name = b.getAttribute("data-camp") || "";
    const dates = b.getAttribute("data-dates") || "";
    b.setAttribute("aria-busy", "true");
    fetch("/api/saved", { method: "POST", credentials: "same-origin", headers: { "Content-Type": "application/json", Accept: "application/json" }, body: JSON.stringify({ camp: slug, name, dates, week }) })
      .then((r) => {
        b.removeAttribute("aria-busy");
        if (r.status === 401 || r.status === 403) { location.href = href; return; }
        if (r.ok) {
          try { if (window.mogulStats && !b.classList.contains("saved")) window.mogulStats.track("save_camp"); } catch (_e) {}
          location.href = "/calendar";
          return;
        }
        location.href = href;
      })
      .catch(() => { b.removeAttribute("aria-busy"); location.href = href; });
  }, true);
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
    const invite = document.getElementById("week-invite");
    if (invite) invite.href = inviteUrl(camp.slug, "");
    return;
  }
  if (stat) stat.hidden = true;
  if (tools) tools.hidden = false;
  if (sel) {
    sel.innerHTML = "";
    const any = document.createElement("option");
    any.value = "";
    any.textContent = "Any week (decide later)";
    any.selected = true;
    sel.appendChild(any);
    camp.weeks.forEach((w) => {
      const o = document.createElement("option");
      o.value = w.start;
      o.textContent = daySpanLabel(w.days);
      sel.appendChild(o);
    });
    sel.value = "";
  }
  const gcal = document.getElementById("week-gcal");
  const invite = document.getElementById("week-invite");
  function current() { return camp.weeks.find((w) => w.start === (sel && sel.value)) || null; }
  // Calendar download / invite still need a real week; keep the previous first-week fallback
  // when the picker is on "Any week (decide later)". Save uses pickedWeek() and stays week-less.
  function toolWeek() { return current() || camp.weeks[0] || null; }
  function sync() {
    const w = toolWeek();
    if (gcal && w) gcal.href = googleUrl(camp, w);
    if (invite) invite.href = inviteUrl(camp.slug, w ? w.start : "");
    syncSaveWeek();
  }
  if (sel) sel.addEventListener("change", sync);
  sync();
  const icsBtn = document.getElementById("week-ics");
  if (icsBtn) icsBtn.addEventListener("click", () => {
    const w = toolWeek();
    if (!w) return;
    const ev = eventForWeek(camp, w);
    dl((camp.slug || "camp") + "-" + w.start + ".ics", renderIcs([ev], { calname: camp.name }));
  });
}

const api = {
  HOURS_MISSING, NO_SPOTS, addIsoDays, validHours, campHours, campDays, bydayList, groupWeeks, weeksForSessions,
  fmtTime, fmtRange, daySpanLabel, hoursCaveat, eventDescription, googleUrl, inviteUrl, icsEscape, foldLine, icsStamp,
  veventLines, renderIcs, sessionEvents, eventForWeek, allDaySpan, VTIMEZONE,
};
if (typeof window !== "undefined") {
  window.AKCCal = api;
  const bootAll = () => { bootCampPage(); bootSaveWeek(); };
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", bootAll);
  else bootAll();
}
export { HOURS_MISSING, NO_SPOTS, VTIMEZONE };
