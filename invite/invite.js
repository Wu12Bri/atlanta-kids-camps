import {
  apiBase, googleUrl, eventForWeek, renderIcs, daySpanLabel, fmtTime, campHours, hoursCaveat, HOURS_MISSING, NO_SPOTS,
} from "../calendar.js";

const $ = (id) => document.getElementById(id);
const params = new URLSearchParams(location.search);
const id = params.get("id") || "";
const manageToken = (location.hash.match(/manage=([A-Za-z0-9_-]+)/) || [])[1] || "";

function dl(filename, text) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([text], { type: "text/calendar" }));
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 500);
}
function p(text, cls) {
  const n = document.createElement("p");
  if (cls) n.className = cls;
  n.textContent = text;
  return n;
}
function httpsLink(href, text) {
  const a = document.createElement("a");
  if (/^https:\/\/[^\s]+$/.test(href)) { a.href = href; a.target = "_blank"; a.rel = "noopener noreferrer"; }
  a.textContent = text;
  return a;
}
function campFrom(inv) {
  return {
    slug: inv.camp_slug, name: inv.camp_name, area: inv.area || "",
    source_url: inv.source_url || "", last_checked: inv.last_checked || "",
    hours_start: inv.hours_start, hours_end: inv.hours_end, hours_year: inv.hours_year,
  };
}
function hoursLine(inv) {
  const camp = campFrom(inv);
  const hours = campHours(camp);
  if (!hours) return HOURS_MISSING;
  const caveat = hoursCaveat(camp, Number(String(inv.week.start).slice(0, 4)));
  return "Camp day " + fmtTime(hours.start) + "–" + fmtTime(hours.end) + " (America/New_York)" + (caveat ? " " + caveat : "");
}
function addCalendar(parent, inv) {
  const camp = campFrom(inv);
  const row = document.createElement("div");
  row.className = "card-actions";
  const g = document.createElement("a");
  g.className = "btn sm";
  g.target = "_blank";
  g.rel = "noopener";
  g.textContent = "Google Calendar";
  g.href = googleUrl(camp, inv.week);
  const ics = document.createElement("button");
  ics.type = "button";
  ics.className = "btn sm ghost";
  ics.textContent = "Apple / Outlook (.ics)";
  ics.addEventListener("click", () => {
    const ev = eventForWeek(camp, inv.week);
    dl((inv.camp_slug || "camp") + "-" + inv.week.start + ".ics", renderIcs([ev], { calname: inv.camp_name }));
  });
  row.append(g, ics);
  parent.append(row);
}
const STATUS = [
  ["in", "In"],
  ["maybe", "Maybe"],
  ["out", "Can’t make it"],
];
function roster(rsvps, manage, onRemove) {
  const wrap = document.createElement("div");
  STATUS.forEach(([key, label]) => {
    const rows = (rsvps || []).filter((r) => r.status === key);
    const block = document.createElement("div");
    block.className = "rsvp-block";
    const h = document.createElement("h3");
    h.textContent = label + " (" + rows.length + ")";
    const ul = document.createElement("ul");
    if (!rows.length) ul.append(p("No one yet.", "small"));
    rows.forEach((r) => {
      const li = document.createElement("li");
      const name = document.createElement("span");
      name.textContent = r.name + (r.kids ? " · " + r.kids + (r.kids === 1 ? " kid" : " kids") : "");
      li.append(name);
      if (manage && r.id) {
        const b = document.createElement("button");
        b.type = "button";
        b.className = "btn ghost xs";
        b.textContent = "Remove";
        b.addEventListener("click", () => onRemove(r.id));
        li.append(b);
      }
      ul.append(li);
    });
    block.append(h, ul);
    wrap.append(block);
  });
  return wrap;
}

async function api(path, opts) {
  const base = apiBase();
  if (!base) throw new Error("Invite links aren’t available yet.");
  const headers = Object.assign({ Accept: "application/json" }, (opts && opts.headers) || {});
  const r = await fetch(base + path, Object.assign({ credentials: "omit", headers }, opts || {}));
  const j = await r.json().catch(() => ({}));
  return { r, j };
}

function render(inv, manage) {
  $("invite-title").textContent = inv.camp_name || "Camp week";
  $("invite-lede").textContent = manage
    ? "Only you have this manage link."
    : (inv.organizer_name ? inv.organizer_name + " invited you" : "Camp week");
  const root = $("invite-root");
  root.replaceChildren();
  const card = document.createElement("article");
  card.className = "invite-card";
  card.append(p(daySpanLabel(inv.week.days)));
  card.append(p(hoursLine(inv), "small"));
  if (inv.area) card.append(p(inv.area));
  if (inv.price_week) card.append(p(inv.price_week));
  if (inv.price_note) card.append(p(inv.price_note, "small note-text"));
  if (inv.note) {
    const note = p(inv.organizer_name ? inv.organizer_name + ": " + inv.note : inv.note, "note-text");
    card.append(note);
  }
  const links = document.createElement("p");
  if (inv.camp_path && /^\/camps\/[a-z0-9-]+\/$/.test(inv.camp_path)) {
    const page = document.createElement("a");
    page.href = ".." + inv.camp_path;
    page.textContent = "Camp page";
    links.append(page, document.createTextNode(" · "));
  }
  if (inv.source_url) links.append(httpsLink(inv.source_url, "Official camp link"));
  card.append(links);
  card.append(p(NO_SPOTS, "notice"));
  if (inv.closed) card.append(p("The organizer closed this invite.", "small"));
  root.append(card);

  const people = document.createElement("div");
  people.id = "roster";
  people.append(roster(inv.rsvps, manage, (rid) => manageAction("remove", rid)));
  root.append(people);

  if (manage) {
    const tools = document.createElement("div");
    tools.className = "card-actions";
    const close = document.createElement("button");
    close.type = "button";
    close.className = "btn sm ghost";
    close.textContent = inv.closed ? "Invite closed" : "Close invite";
    close.disabled = !!inv.closed;
    close.addEventListener("click", () => { if (confirm("Close this invite? Friends won’t be able to RSVP.")) manageAction("close"); });
    tools.append(close);
    root.append(tools, p("Only you can see the Remove and Close controls. Everyone else sees first names.", "small"));
  }

  const confirmBox = document.createElement("div");
  confirmBox.id = "rsvp-confirm";
  confirmBox.className = "invite-out";
  confirmBox.hidden = true;
  root.append(confirmBox);

  if (!manage && !inv.closed) {
    const form = document.createElement("form");
    form.className = "invite-card";
    form.id = "rsvp-form";
    const nameLab = document.createElement("label");
    nameLab.htmlFor = "rsvp-name";
    nameLab.textContent = "Your first name";
    const name = document.createElement("input");
    name.id = "rsvp-name";
    name.maxLength = 40;
    name.required = true;
    name.autocomplete = "given-name";
    const kidLab = document.createElement("label");
    kidLab.htmlFor = "rsvp-kids";
    kidLab.textContent = "Kids coming (optional)";
    const kids = document.createElement("input");
    kids.id = "rsvp-kids";
    kids.inputMode = "numeric";
    kids.min = "1";
    kids.max = "12";
    const honey = document.createElement("input");
    honey.className = "hp";
    honey.tabIndex = -1;
    honey.autocomplete = "off";
    honey.id = "rsvp-honey";
    const actions = document.createElement("div");
    actions.className = "card-actions";
    [["in", "I’m in", "btn sm"], ["maybe", "Maybe", "btn sm ghost"], ["out", "Can’t make it", "btn sm ghost"]].forEach(([status, label, cls]) => {
      const b = document.createElement("button");
      b.type = "button";
      b.className = cls;
      b.dataset.status = status;
      b.textContent = label;
      actions.append(b);
    });
    const err = p("", "err");
    err.id = "rsvp-err";
    form.append(nameLab, name, kidLab, kids, honey, actions, err);
    form.addEventListener("click", (e) => {
      const b = e.target.closest("button[data-status]");
      if (!b) return;
      sendRsvp(b.dataset.status, confirmBox, err);
    });
    root.append(form);
  }
}

async function sendRsvp(status, box, err) {
  err.textContent = "";
  const name = $("rsvp-name").value.trim();
  const kidsRaw = $("rsvp-kids").value.trim();
  const honey = $("rsvp-honey").value;
  if (!name) { err.textContent = "Add a first name."; return; }
  const body = { name, status, _honey: honey };
  if (kidsRaw) body.kids = Number(kidsRaw);
  const { r, j } = await api("/invites/" + encodeURIComponent(id) + "/rsvp", {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
  });
  if (!r.ok) { err.textContent = j.error || "Couldn’t save that."; return; }
  const labels = { in: "You’re in", maybe: "You said maybe", out: "You can’t make it" };
  box.hidden = false;
  box.replaceChildren(p((labels[status] || "Saved") + ", " + (j.name || name) + "."));
  if (status !== "out" && j.invite) {
    box.append(p("Add this week to your calendar:"));
    addCalendar(box, j.invite);
  }
  if (j.invite) {
    const people = $("roster");
    if (people) { people.replaceChildren(); people.append(roster(j.invite.rsvps, false)); }
  }
}

async function manageAction(action, rsvpId) {
  const headers = { "Content-Type": "application/json", "X-Manage-Token": manageToken };
  const { r, j } = await api("/invites/" + encodeURIComponent(id) + "/manage", {
    method: "POST", headers, body: JSON.stringify({ action, rsvp_id: rsvpId || "", token: manageToken }),
  });
  if (!r.ok) { alert(j.error || "Couldn’t update the invite."); return; }
  render(j, true);
}

async function main() {
  if (!/^[A-Za-z0-9_-]{20,48}$/.test(id)) {
    $("invite-title").textContent = "Invite link needed";
    $("invite-lede").textContent = "Open the link a parent shared with you. It looks like /invite/?id=…";
    return;
  }
  const path = manageToken ? "/invites/" + encodeURIComponent(id) + "/manage" : "/invites/" + encodeURIComponent(id);
  const headers = manageToken ? { "X-Manage-Token": manageToken } : {};
  let res;
  try { res = await api(path, { headers }); }
  catch (e) {
    $("invite-lede").textContent = e.message || "Couldn’t load this invite.";
    return;
  }
  const { r, j } = res;
  if (j && j.expired) {
    $("invite-title").textContent = j.camp_name || "Invite expired";
    $("invite-lede").textContent = "This invite has expired.";
    const root = $("invite-root");
    root.replaceChildren(p("Invites close 30 days after the camp week ends."));
    if (j.source_url) {
      const line = document.createElement("p");
      line.append(httpsLink(j.source_url, "Official camp link"));
      root.append(line);
    }
    return;
  }
  if (!r.ok) {
    $("invite-title").textContent = "Invite not found";
    $("invite-lede").textContent = j.error || "That link doesn’t match an invite.";
    return;
  }
  render(j, !!manageToken);
}

main();
