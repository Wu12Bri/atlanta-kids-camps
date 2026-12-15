#!/usr/bin/env python3
"""Check camp-week calendars: weekday derivation, Google links, and RFC 5545 .ics.

Compares tools/cal_weeks.py with calendar.js for every published session, then
parses generated .ics files with the icalendar package. Exit 1 on any mismatch.
"""
import datetime, importlib.util, json, os, subprocess, sys
from collections import Counter

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("cal_weeks", os.path.join(R, "tools", "cal_weeks.py"))
cw = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cw)

try:
    from icalendar import Calendar
except ImportError:
    print("icalendar package is not installed (pip install icalendar)")
    sys.exit(1)

NODE = r"""
import { readFileSync } from "fs";
import { weeksForSessions, googleUrl, eventForWeek, renderIcs, sessionEvents, campDays, campHours, HOURS_MISSING } from "./calendar.js";
const data = JSON.parse(readFileSync("data.json", "utf8"));
const stamp = "20261215T120000Z";
const out = [];
for (const c of data.camps) {
  if (!c.sessions) continue;
  const weeks = weeksForSessions(c.sessions);
  const sess = [];
  for (const se of c.sessions) {
    const days = campDays(se.start, se.end);
    const evs = sessionEvents(c, "s0");
    const ev = evs.find((e) => e.days[0] === days[0] && e.days.length === days.length);
    sess.push({ start: se.start, end: se.end, days, ics: ev ? renderIcs([ev], { stamp, calname: c.name }) : "" });
  }
  out.push({
    slug: c.slug,
    hours: !!campHours(c),
    weeks: weeks.map((w) => ({
      start: w.start, end: w.end, days: w.days, byday: w.byday, year: w.year,
      gcal: googleUrl(c, w),
      ics: renderIcs([eventForWeek(c, w)], { stamp, calname: c.name }),
    })),
    sess,
  });
}
process.stdout.write(JSON.stringify(out));
"""


def expand_days(days):
    """Expand FREQ=DAILY;BYDAY;COUNT the same way the RRULE is built."""
    if len(days) <= 1:
        return list(days)
    by = set(cw.byday_list(days))
    first = datetime.date.fromisoformat(days[0])
    got, d = [], first
    while len(got) < len(days) and d < first + datetime.timedelta(days=800):
        code = cw.BY[(d.weekday() + 1) % 7]
        if code in by:
            got.append(d.isoformat())
        d += datetime.timedelta(days=1)
    return got


def check_ics(text, days, timed, label):
    bad = []
    raw = text.encode("utf-8")
    if b"\n" in raw.replace(b"\r\n", b""):
        bad.append(label + ": LF not CRLF")
    if not raw.endswith(b"\r\n"):
        bad.append(label + ": missing trailing CRLF")
    for i, line in enumerate(raw.split(b"\r\n")):
        if line == b"" and i == len(raw.split(b"\r\n")) - 1:
            continue
        if len(line) > 75:
            bad.append(f"{label}: line {i+1} is {len(line)} octets")
        if i and line and not line.startswith(b" ") and line[:1] not in b"ABCDEFGHIJKLMNOPQRSTUVWXYZ":
            bad.append(f"{label}: odd line {i+1}")
    try:
        cal = Calendar.from_ical(text)
    except Exception as ex:
        return bad + [f"{label}: icalendar parse {ex}"]
    evs = [c for c in cal.walk("VEVENT")]
    if len(evs) != 1:
        bad.append(f"{label}: {len(evs)} VEVENTs")
        return bad
    ev = evs[0]
    if not ev.get("uid") or not str(ev.get("uid")).endswith("@atlantakidscamps.com"):
        bad.append(label + ": UID")
    if not ev.get("dtstamp"):
        bad.append(label + ": DTSTAMP")
    if not ev.get("summary"):
        bad.append(label + ": SUMMARY")
    desc = str(ev.get("description") or "")
    if timed:
        if "America/New_York" not in desc and "TZID" not in text:
            bad.append(label + ": missing timezone")
        if "BEGIN:VTIMEZONE" not in text or "TZID:America/New_York" not in text:
            bad.append(label + ": VTIMEZONE")
        if cw.HOURS_MISSING in desc:
            bad.append(label + ": hours text on a timed event")
        dt = ev.decoded("dtstart")
        if getattr(dt, "tzinfo", None) is None and not isinstance(dt, datetime.date):
            bad.append(label + ": dtstart naive")
    else:
        if cw.HOURS_MISSING not in desc:
            bad.append(label + ": missing hours-not-posted text")
        if "RRULE:FREQ=" in text and "VALUE=DATE" not in text:
            bad.append(label + ": all-day should be VALUE=DATE")
    if "Atlanta Kids Camps" not in desc:
        bad.append(label + ": missing no-spots line")
    rule = ev.get("rrule")
    if len(days) > 1:
        if not rule:
            bad.append(label + ": missing RRULE")
        else:
            freq = "".join(rule.get("FREQ") or [])
            count = list(rule.get("COUNT") or [])
            byday = [str(x) for x in (rule.get("BYDAY") or [])]
            if freq != "DAILY":
                bad.append(label + ": FREQ " + freq)
            if count != [len(days)]:
                bad.append(label + f": COUNT {count} != {len(days)}")
            if byday != cw.byday_list(days):
                bad.append(label + f": BYDAY {byday}")
        if expand_days(days) != days:
            bad.append(label + ": RRULE expansion != camp days")
    elif rule:
        bad.append(label + ": single day should not have RRULE")
    return bad


def main():
    data = json.load(open(os.path.join(R, "data.json")))
    proc = subprocess.run(["node", "--input-type=module", "-e", NODE], cwd=R, capture_output=True, text=True)
    if proc.returncode != 0:
        print(proc.stderr)
        return 1
    js = {row["slug"]: row for row in json.loads(proc.stdout)}
    bad = []
    camps = [c for c in data["camps"] if c.get("sessions")]
    hours_camps = 0
    week_n = 0
    odd = Counter()
    for c in camps:
        hours = cw.camp_hours(c)
        if hours:
            hours_camps += 1
        j = js.get(c["slug"])
        if not j:
            bad.append((c["slug"], "missing from calendar.js"))
            continue
        if bool(hours) != j["hours"]:
            bad.append((c["slug"], "hours flag mismatch"))
        py_weeks = cw.weeks_for_sessions(c["sessions"])
        if len(py_weeks) != len(j["weeks"]):
            bad.append((c["slug"], f"week count py {len(py_weeks)} js {len(j['weeks'])}"))
            continue
        for w, jw in zip(py_weeks, j["weeks"]):
            week_n += 1
            if w["days"] != jw["days"] or w["byday"] != jw["byday"] or w["start"] != jw["start"] or w["end"] != jw["end"]:
                bad.append((c["slug"], f"week mismatch {w['start']}"))
                continue
            for d in w["days"]:
                if datetime.date.fromisoformat(d).weekday() >= 5:
                    bad.append((c["slug"], "weekend " + d))
            years = {se["start"][:4] for se in c["sessions"]} | {se["end"][:4] for se in c["sessions"]}
            if str(w["year"]) not in years:
                bad.append((c["slug"], "year not announced " + str(w["year"])))
            g = cw.google_url(c, w)
            if g != jw["gcal"]:
                bad.append((c["slug"], "google url mismatch " + w["start"]))
            if hours:
                if "ctz=America%2FNew_York" not in g or "T" not in g.split("dates=")[1][:20]:
                    bad.append((c["slug"], "timed google link missing ctz/time"))
            else:
                if "ctz=" in g or cw.HOURS_MISSING.replace(" ", "%20") not in g and "Hours%20not%20posted" not in g:
                    # details are encoded; the em dash is percent-encoded. Check the phrase start.
                    if "Hours%20not%20posted%20yet" not in g:
                        bad.append((c["slug"], "all-day google link missing hours note"))
            if len(w["days"]) > 1 and "recur=RRULE" not in g and "recur=" not in g:
                bad.append((c["slug"], "missing recur"))
            if len(w["days"]) > 1 and f"COUNT%3D{len(w['days'])}" not in g and f"COUNT={len(w['days'])}" not in g:
                bad.append((c["slug"], "google COUNT"))
            odd[tuple(w["byday"])] += 1
            bad.extend((c["slug"], b) for b in check_ics(jw["ics"], w["days"], bool(hours), c["slug"] + " " + w["start"]))
        # whole-session feed events
        if len(j["sess"]) != len(c["sessions"]):
            bad.append((c["slug"], "session count"))
        for se, jsse in zip(c["sessions"], j["sess"]):
            days = cw.camp_days(se["start"], se["end"])
            if days != jsse["days"]:
                bad.append((c["slug"], "session days " + se["start"]))
                continue
            if not days:
                if jsse["ics"]:
                    bad.append((c["slug"], "empty session still has ics"))
                continue
            if expand_days(days) != days:
                bad.append((c["slug"], "session RRULE would invent or drop " + se["start"]))
            bad.extend((c["slug"], b) for b in check_ics(jsse["ics"], days, bool(hours), c["slug"] + " session " + se["start"]))
    print(f"camps with sessions: {len(camps)}; with hours: {hours_camps}; weeks: {week_n}")
    print("weekday sets:", dict(odd))
    # folding of a long escaped line
    long = cw.event_description({"name": "X", "last_checked": "2026-12-15", "source_url": "https://example.com/" + ("a" * 180), "hours_start": None, "hours_end": None}, False, "2027-06-14")
    if len(long.encode()) < 80:
        bad.append(("fold", "description unexpectedly short"))
    # Invite friends points at the separate live site, with week only when a date is chosen.
    invite_js = subprocess.run(
        ["node", "--input-type=module", "-e",
         'import { inviteUrl } from "./calendar.js";'
         'const a = inviteUrl("school-of-rock-east-cobb-music-camps", "2027-06-21");'
         'const b = inviteUrl("school-of-rock-east-cobb-music-camps", "");'
         'if (a !== "https://akc-invites.atlantakidscamps.workers.dev/new?camp=school-of-rock-east-cobb-music-camps&week=2027-06-21") process.exit(2);'
         'if (b !== "https://akc-invites.atlantakidscamps.workers.dev/new?camp=school-of-rock-east-cobb-music-camps") process.exit(3);'
         'process.stdout.write(a + "\\n" + b);'],
        cwd=R, capture_output=True, text=True)
    if invite_js.returncode != 0:
        bad.append(("invite", invite_js.stderr or invite_js.stdout or "invite url"))
    else:
        lines = invite_js.stdout.splitlines()
        py_a = cw.invite_url("school-of-rock-east-cobb-music-camps", "2027-06-21")
        py_b = cw.invite_url("school-of-rock-east-cobb-music-camps", None)
        if lines[0] != py_a or lines[1] != py_b:
            bad.append(("invite", f"py/js mismatch {py_a} {py_b} vs {lines}"))
        if "week=" in py_b:
            bad.append(("invite", "week param present when no week"))
    print(f"problems: {len(bad)}")
    for b in bad[:40]:
        print(" ", b)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
