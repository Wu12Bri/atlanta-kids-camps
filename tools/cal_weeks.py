"""Weekday/hour calendar facts for published camp sessions. Mirrors calendar.js.

Days are weekdays inside each session's start/end. Hours are used only when both
hours_start and hours_end are valid HH:MM values. Nothing is guessed.
"""
import datetime
from urllib.parse import quote

HOURS_MISSING = "Hours not posted yet \u2014 check with the camp"
NO_SPOTS = "Atlanta Kids Camps doesn\u2019t hold spots \u2014 each family registers directly with the camp."
ORDER = ["MO", "TU", "WE", "TH", "FR"]
BY = ["SU", "MO", "TU", "WE", "TH", "FR", "SA"]
MONS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
WDNAME = {"MO": "Mon", "TU": "Tue", "WE": "Wed", "TH": "Thu", "FR": "Fri"}
WDFULL = {"SU": "Sun", "MO": "Mon", "TU": "Tue", "WE": "Wed", "TH": "Thu", "FR": "Fri", "SA": "Sat"}
# encodeURIComponent leaves these unescaped
_SAFE = "-_.!~*'()"


def _parse(iso):
    y, m, d = (int(x) for x in iso.split("-"))
    return datetime.date(y, m, d)


def add_iso_days(iso, n):
    return (_parse(iso) + datetime.timedelta(days=n)).isoformat()


def valid_hours(t):
    if not isinstance(t, str) or len(t) != 5 or t[2] != ":":
        return False
    hh, mm = t.split(":")
    if not (hh.isdigit() and mm.isdigit()):
        return False
    h, m = int(hh), int(mm)
    return 0 <= h <= 23 and 0 <= m <= 59


def camp_hours(camp):
    a, b = camp.get("hours_start"), camp.get("hours_end")
    if not (valid_hours(a) and valid_hours(b)):
        return None
    if a >= b:
        return None
    return (a, b)


def camp_days(start, end):
    if not (isinstance(start, str) and isinstance(end, str) and len(start) == 10 and len(end) == 10 and end >= start):
        return []
    try:
        d, last = _parse(start), _parse(end)
    except ValueError:
        return []
    out, steps = [], 0
    while d <= last:
        steps += 1
        if steps > 800:
            return []
        if d.weekday() < 5:
            out.append(d.isoformat())
        d += datetime.timedelta(days=1)
    return out


def byday_list(days):
    # date.weekday() is Mon=0..Sun=6; JS getUTCDay() is Sun=0. BY is indexed the JS way.
    have = {BY[(_parse(d).weekday() + 1) % 7] for d in days}
    return [c for c in ORDER if c in have]


def group_weeks(days):
    weeks = []
    for d in days:
        wd = (_parse(d).weekday() + 1) % 7  # JS getUTCDay
        monday = add_iso_days(d, 1 - wd)
        if not weeks or weeks[-1]["monday"] != monday:
            weeks.append({"monday": monday, "start": d, "end": d, "days": [d]})
        else:
            weeks[-1]["end"] = d
            weeks[-1]["days"].append(d)
    out = []
    for w in weeks:
        out.append({
            "start": w["start"], "end": w["end"], "days": list(w["days"]),
            "byday": byday_list(w["days"]), "year": int(w["start"][:4]),
        })
    return out


def weeks_for_sessions(sessions):
    weeks = []
    for se in sessions or []:
        if not se or not isinstance(se.get("start"), str) or not isinstance(se.get("end"), str):
            continue
        years = {se["start"][:4], se["end"][:4]}
        for w in group_weeks(camp_days(se["start"], se["end"])):
            if str(w["year"]) in years:
                weeks.append(w)
    return weeks


def upcoming_weeks(sessions, today=None):
    today = today or datetime.date.today()
    return [w for w in weeks_for_sessions(sessions) if _parse(w["end"]) >= today]


def fmt_time(t):
    h, m = (int(x) for x in t.split(":"))
    ap = "am" if h < 12 else "pm"
    h12 = h % 12 or 12
    return f"{h12}{'' if m == 0 else ':%02d' % m}{ap}"


def _byname(d):
    return WDFULL[BY[(d.weekday() + 1) % 7]]


def fmt_range(a, b):
    da, db = _parse(a), _parse(b)
    ma, mb = MONS[da.month - 1], MONS[db.month - 1]
    if a == b:
        return f"{_byname(da)} {ma} {da.day}, {da.year}"
    if da.month == db.month and da.year == db.year:
        return f"{ma} {da.day}\u2013{db.day}, {da.year}"
    if da.year == db.year:
        return f"{ma} {da.day} \u2013 {mb} {db.day}, {da.year}"
    return f"{ma} {da.day}, {da.year} \u2013 {mb} {db.day}, {db.year}"


def day_span_label(days):
    names = [WDNAME[c] for c in byday_list(days)]
    span = names[0] if len(names) <= 1 else names[0] + "\u2013" + names[-1]
    return fmt_range(days[0], days[-1]) + ((" \u00b7 " + span) if span else "")


def hours_caveat(camp, year):
    y = camp.get("hours_year")
    try:
        y = int(y) if y else 0
    except (TypeError, ValueError):
        y = 0
    if not y or not year or y >= int(year):
        return ""
    return f"Hours shown were published for {y}; confirm {year} hours with the camp."


def event_description(camp, timed, first_day):
    parts = []
    if timed:
        parts.append(f"Camp day {camp['hours_start']}\u2013{camp['hours_end']} America/New_York.")
    else:
        parts.append(HOURS_MISSING)
    caveat = hours_caveat(camp, int(first_day[:4]) if first_day else None)
    if caveat:
        parts.append(caveat)
    if camp.get("last_checked"):
        parts.append(f"Dates from the provider page, checked {camp['last_checked']}.")
    parts.append("Confirm with the camp.")
    parts.append(NO_SPOTS)
    if camp.get("source_url"):
        parts.append("Official page: " + camp["source_url"])
    return " ".join(parts)


INVITE_NEW = "https://akc-invites.atlantakidscamps.workers.dev/new"

def invite_url(slug, week=None):
    """Link to the separate invite site. Omit week when it is not a real ISO date."""
    q = "camp=" + quote(slug or "", safe="")
    if isinstance(week, str) and len(week) == 10 and week[4] == "-" and week[7] == "-":
        q += "&week=" + quote(week, safe="")
    return INVITE_NEW + "?" + q

def _enc(s):
    return quote(s, safe=_SAFE)


def google_url(camp, week):
    hours = camp_hours(camp)
    days = week["days"]
    first = days[0].replace("-", "")
    if hours:
        dates = f"{first}T{hours[0].replace(':', '')}00/{first}T{hours[1].replace(':', '')}00"
        ctz = "&ctz=America%2FNew_York"
    else:
        dates = first + "/" + add_iso_days(days[0], 1).replace("-", "")
        ctz = ""
    recur = ""
    if len(days) > 1:
        rule = "RRULE:FREQ=DAILY;BYDAY=" + ",".join(byday_list(days)) + ";COUNT=" + str(len(days))
        recur = "&recur=" + _enc(rule)
    return ("https://calendar.google.com/calendar/render?action=TEMPLATE&text=" + _enc(camp.get("name") or "")
            + "&dates=" + dates + ctz + recur
            + "&details=" + _enc(event_description(camp, bool(hours), days[0]))
            + "&location=" + _enc(camp.get("area") or ""))
