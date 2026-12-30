#!/usr/bin/env python3
"""Computed current-offering state for each listing.

A listing is between seasons only when it has no upcoming sessions, no upcoming
reg_dates, and its dates/status text shows only past dates. If the text is
ambiguous (year-round, 2027 not announced, missing years), treat it as current.

Never invents dates. last_season_note is copied from facts already in the listing.
"""
import datetime
import re

NO_DATES = "No dates available at this time — check back"
NO_DATES_SAVE = "No dates available at this time"
RECHECK_DAYS = 14

MON = {
    "jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6,
    "jul": 7, "aug": 8, "sep": 9, "sept": 9, "oct": 10, "nov": 11, "dec": 12,
}
MO = r"(Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|June?|July?|Aug(?:ust)?|Sept?(?:ember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)"
DAY = r"(\d{1,2})(?:st|nd|rd|th)?"
YEAR = r"(20\d\d)"

WAIT_RX = re.compile(
    r"not yet announced|not announced yet|not yet posted|not posted|"
    r"coming soon|check back|on hold|will be announced|tba\b|"
    r"dates are not labeled|year not labeled|not labeled as 2027|"
    r"2027 dates are not|2027 not announced|registration is on hold",
    re.I,
)
ONGOING_RX = re.compile(
    r"year[- ]round|ongoing|school year|every month|seasonal sessions|"
    r"ongoing sessions|ongoing seasonal|drop in",
    re.I,
)
SUMMER_RX = re.compile(r"\bsummer\b", re.I)
BREAK_RX = re.compile(
    r"school[- ]break|fall break|winter break|spring break|holiday|"
    r"february break|christmas break|thanksgiving",
    re.I,
)
ISO_RX = re.compile(r"\b(20\d\d-\d{2}-\d{2})\b")
RANGE_RX = re.compile(
    MO + r"\.?\s+" + DAY + r"\s*[–\-]\s*(?:" + MO + r"\.?\s+)?" + DAY
    + r"(?:\s*,?\s*" + YEAR + r"|\s*\(" + YEAR + r"\))?",
    re.I,
)
SINGLE_RX = re.compile(
    MO + r"\.?\s+" + DAY + r"(?:\s*,?\s*" + YEAR + r")?",
    re.I,
)
ANNOUNCE_RX = re.compile(
    r"(?:opens?|opening|announce[sd]?|posted)\s+(?:on\s+)?"
    r"(?:(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun)[a-z]*\.?,?\s+)?"
    + MO + r"\.?\s+" + DAY + r"(?:,?\s*" + YEAR + r")?",
    re.I,
)


def today_iso(today=None):
    if today is None:
        return datetime.date.today().isoformat()
    if isinstance(today, datetime.date):
        return today.isoformat()
    return str(today)


def _month(tok):
    return MON[tok[:4].lower().rstrip(".")] if tok.lower().startswith("sept") else MON[tok[:3].lower()]


def _year_near(text, pos, month, explicit):
    if explicit:
        return int(explicit)
    window = text[max(0, pos - 48): pos + 48]
    years = [int(y) for y in re.findall(r"20\d\d", window)]
    if years:
        return years[0]
    return None


def _safe_date(year, month, day):
    try:
        return datetime.date(year, month, day)
    except ValueError:
        return None


def dated_ends(text):
    """End dates mentioned in listing text. Skips matches with no year."""
    text = text or ""
    ends = []
    for m in ISO_RX.finditer(text):
        try:
            ends.append(datetime.date.fromisoformat(m.group(1)))
        except ValueError:
            pass
    used = set()
    for m in RANGE_RX.finditer(text):
        m1 = _month(m.group(1))
        d1 = int(m.group(2))
        m2 = _month(m.group(3)) if m.group(3) else m1
        d2 = int(m.group(4))
        year = _year_near(text, m.start(), m2, m.group(5) or m.group(6))
        if not year:
            continue
        end = _safe_date(year, m2, d2)
        if end:
            ends.append(end)
            used.add((m.start(), m.end()))
    for m in SINGLE_RX.finditer(text):
        if any(a <= m.start() < b for a, b in used):
            continue
        month = _month(m.group(1))
        day = int(m.group(2))
        year = _year_near(text, m.start(), month, m.group(3))
        if not year:
            continue
        end = _safe_date(year, month, day)
        if end:
            ends.append(end)
    return ends


def _blob(c):
    return " ".join(str(c.get(k) or "") for k in ("dates", "status_flag", "registration", "name", "category"))


def upcoming_sessions(c, today=None):
    today = today_iso(today)
    out = []
    for s in c.get("sessions") or []:
        end = s.get("end") or s.get("start") or ""
        if end and end >= today:
            out.append(s)
    return out


def upcoming_regs(c, today=None):
    today = today_iso(today)
    return [r for r in (c.get("reg_dates") or []) if r.get("date") and r["date"] >= today]


def is_ongoing(c):
    if c.get("type") == "class":
        dates = c.get("dates") or ""
        if ONGOING_RX.search(dates) or "year not stated" in dates.lower() or "years are not stated" in dates.lower():
            return True
        if not dated_ends(dates + " " + (c.get("status_flag") or "")):
            return True
    return bool(ONGOING_RX.search(c.get("dates") or ""))


def waiting_for_next(c):
    blob = _blob(c)
    if WAIT_RX.search(blob):
        return True
    # "2027" plus a not-yet phrase already covered; a bare 2027 offering is current.
    dates = (c.get("dates") or "") + " " + (c.get("status_flag") or "")
    if "2027" in dates and not WAIT_RX.search(dates):
        ends = dated_ends(dates)
        today = datetime.date.today()
        if any(d >= today for d in ends):
            return False
        if re.search(r"2027", dates) and not ends:
            # Mentions 2027 without a parseable past-only calendar.
            if re.search(r"2027.{0,40}(?:week|june|july|session|camp|break)", dates, re.I):
                return False
    return False


def between_seasons(c, today=None):
    """True only when published offerings are clearly all in the past."""
    today_s = today_iso(today)
    today_d = datetime.date.fromisoformat(today_s)
    if upcoming_sessions(c, today_s) or upcoming_regs(c, today_s):
        return False
    if is_ongoing(c) or waiting_for_next(c):
        return False
    text = (c.get("dates") or "") + " " + (c.get("status_flag") or "")
    ends = dated_ends(text)
    for s in c.get("sessions") or []:
        end = s.get("end") or s.get("start")
        if end:
            try:
                ends.append(datetime.date.fromisoformat(end))
            except ValueError:
                pass
    if not ends:
        return False
    if any(d >= today_d for d in ends):
        return False
    # Need an explicit past calendar, not a vague season label.
    return True


def summer_only(c):
    if not c.get("summer"):
        return False
    tags = set(c.get("interests") or [])
    if "break" in tags:
        return False
    blob = (c.get("dates") or "") + " " + (c.get("category") or "") + " " + (c.get("name") or "")
    if BREAK_RX.search(blob) and not SUMMER_RX.search(c.get("name") or ""):
        return False
    if BREAK_RX.search(c.get("dates") or ""):
        return False
    return True


def single_offering(c):
    """One camp/program, not a catalog of several camps or seasons."""
    tags = set(c.get("interests") or [])
    dates = c.get("dates") or ""
    name = c.get("name") or ""
    seasons = 0
    if c.get("summer") or SUMMER_RX.search(dates):
        seasons += 1
    if "break" in tags or BREAK_RX.search(dates):
        seasons += 1
    if seasons > 1:
        return False
    if re.search(r"\b(?:camps|programs|classes|lessons)\b", name, re.I) and (
        BREAK_RX.search(dates) or SUMMER_RX.search(dates)
    ) and seasons != 1:
        return False
    # Plural catalog names that list more than one named camp.
    named = re.findall(r"\b(?:Camp|Week)\s+[A-Z0-9]", dates)
    if len(named) >= 2:
        return False
    if re.search(r"\band\b.+\bcamp", dates, re.I) and dates.count("Camp") >= 2:
        return False
    return True


def hide_from_browse(c, today=None):
    return between_seasons(c, today) and single_offering(c) and not summer_only(c)


def show_no_dates_badge(c, today=None):
    return between_seasons(c, today) and not hide_from_browse(c, today)


def last_season_note_from_facts(c):
    """Build a last-season note from dates already on the listing. Never invents."""
    existing = (c.get("last_season_note") or "").strip()
    if existing:
        return existing
    dates = (c.get("dates") or "").strip()
    if not dates:
        return ""
    blob = dates + " " + (c.get("status_flag") or "")
    year_m = re.search(r"20\d\d", blob)
    year = year_m.group(0) if year_m else ""
    # Prefer a compact range already printed in the dates field.
    m = RANGE_RX.search(dates)
    span = ""
    if m:
        span = re.sub(r"\s+", " ", m.group(0)).strip(" ,;")
        span = re.sub(r"\s*\(20\d\d\)", "", span)
        span = re.sub(r",?\s*20\d\d", "", span).strip(" ,;")
    if re.search(r"fall break", blob, re.I) and span:
        return f"Fall break {year} ran {span}".replace("  ", " ").strip()
    if (c.get("summer") or SUMMER_RX.search(blob)) and span:
        label = f"Summer {year}".strip()
        return f"{label} ran {span}".replace("  ", " ").strip()
    if span and year:
        return f"{year} ran {span}"
    # Fall back to the published dates sentence, clipped, still only existing facts.
    clip = re.sub(r"\s+", " ", dates)
    if len(clip) > 80:
        clip = clip[:79].rsplit(" ", 1)[0].rstrip(" ,;:—-") + "…"
    return clip


def known_announcement_window(c, today=None):
    """A future announcement/open date already printed in the listing, if any."""
    today_s = today_iso(today)
    blob = _blob(c)
    found = []
    for m in ANNOUNCE_RX.finditer(blob):
        month = _month(m.group(1))
        day = int(m.group(2))
        year = int(m.group(3)) if m.group(3) else None
        if not year:
            year = 2027 if month <= 7 else 2026
        d = _safe_date(year, month, day)
        if d and d.isoformat() >= today_s:
            found.append(d.isoformat())
    for r in upcoming_regs(c, today_s):
        found.append(r["date"])
    return min(found) if found else None


def suggested_next_check(c, today=None):
    today_d = datetime.date.fromisoformat(today_iso(today))
    known = known_announcement_window(c, today_d)
    if known:
        return known
    return (today_d + datetime.timedelta(days=RECHECK_DAYS)).isoformat()


def browse_dates_text(c, today=None):
    if between_seasons(c, today):
        return NO_DATES
    return c.get("dates") or ""


def camp_page_dates_text(c, today=None):
    if not between_seasons(c, today):
        return c.get("dates") or ""
    note = last_season_note_from_facts(c)
    if note:
        return f"No dates available at this time. Last season: {note}"
    return "No dates available at this time."


def save_dates_text(c, today=None):
    if between_seasons(c, today):
        return NO_DATES_SAVE
    return c.get("dates") or ""


def stamp_fields(c, today=None):
    today = today_iso(today)
    between = between_seasons(c, today)
    hidden = hide_from_browse(c, today)
    badge = show_no_dates_badge(c, today)
    note = last_season_note_from_facts(c) if between else (c.get("last_season_note") or "")
    return {
        "between_seasons": between,
        "hide_from_browse": hidden,
        "no_dates_badge": badge,
        "summer_only": summer_only(c),
        "single_offering": single_offering(c),
        "browse_dates": browse_dates_text(c, today),
        "save_dates": save_dates_text(c, today),
        "last_season_note": note,
        "offering_today": today,
    }


def apply_data_fields(c, today=None):
    """Write optional next_check / last_season_note onto a between-seasons listing."""
    changed = False
    if not between_seasons(c, today):
        return False
    note = last_season_note_from_facts(c)
    if note and c.get("last_season_note") != note:
        c["last_season_note"] = note
        changed = True
    today_s = today_iso(today)
    nxt = c.get("next_check") or ""
    if not nxt or nxt < today_s:
        c["next_check"] = suggested_next_check(c, today)
        changed = True
    return changed


def visible_items(items, today=None):
    return [c for c in items if not hide_from_browse(c, today)]
