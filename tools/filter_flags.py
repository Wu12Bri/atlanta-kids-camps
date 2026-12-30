#!/usr/bin/env python3
"""Computed filter flags from data.json fields only.

Used by sync_pages.py (camps.embedded.js), landing/town builders, and hub pages.
Never invents dates, prices, aftercare, or open-status claims.
"""
import datetime, os, re, sys
sys.dont_write_bytecode = True
_os_dir = os.path.dirname(os.path.abspath(__file__))
if _os_dir not in sys.path:
    sys.path.insert(0, _os_dir)
import offering_state as offering

FEB_START, FEB_END = "2027-02-01", "2027-02-28"
SPRING_START, SPRING_END = "2027-04-01", "2027-04-30"
SUMMER_START, SUMMER_END = "2027-05-01", "2027-08-31"

NOW_OPEN_RX = re.compile(
    r"(?:registration|enrollment|pre-registration(?:/waitlist)?(?:\s+form)?)"
    r"(?:\s+[\w&/'’.-]+){0,10}\s+(?:is\s+)?(?:now\s+)?open\b"
    r"|now open\b"
    r"|open now\b"
    r"|register now\b"
    r"|registration open\b"
    r"|registration links live"
    r"|registration forms now linked"
    r"|forms now linked"
    r"|enrollment open",
    re.I,
)
FUTURE_OPEN_RX = re.compile(
    r"(?:registration|enrollment|pre-registration).{0,60}(?:will open|opens\b|opening soon|coming soon|coming february)"
    r"|will open in"
    r"|opens (?:on |in )?(?:january|february|jan\.?|feb\.?|early 2027)",
    re.I,
)
NEG_2027_RX = re.compile(
    r"2027 dates not announced yet\.?|"
    r"2027 session dates not (?:yet )?(?:announced|posted)\.?|"
    r"2027 not announced yet|"
    r"summer 2027 dates not yet posted|"
    r"2027 dates not yet announced|"
    r"no separate 2027 opening date is posted|"
    r"2027 hours not announced yet|"
    r"year not labeled 2027|"
    r"2027 price not announced|"
    r"2027 registration dates? (?:are|is) not(?: yet)? announced|"
    r"not labeled as 2027|"
    r"dates are not labeled as 2027",
    re.I,
)
FEB_CAMP_RX = re.compile(
    r"february break|"
    r"winter break.{0,50}(?:feb(?:ruary)?|2027)|"
    r"winter feb(?:ruary)?|"
    r"feb(?:ruary)?\.?\s*15(?:th)?\s*[–\-]\s*19|"
    r"february 15th\s*-\s*19th|"
    r"feb(?:ruary)?\.?\s*6\s*[–\-]\s*20|"
    r"feb(?:ruary)?\.?\s*15\s*[–\-]\s*17",
    re.I,
)
SPRING_CAMP_RX = re.compile(
    r"spring break|"
    r"spring holidays|"
    r"spring(?:\s+break)?:?\s*apr(?:il)?",
    re.I,
)
YEAR_RX = re.compile(r"year[- ]round|ongoing|school year|every month|seasonal sessions", re.I)
SUMMER_RX = re.compile(r"\bsummer\b", re.I)


def _blob(c, keys=("dates", "status_flag", "registration", "price_note", "category", "name")):
    return " ".join(str(c.get(k) or "") for k in keys)


def _sessions(c):
    return c.get("sessions") or []


def _overlaps(c, start, end):
    for s in _sessions(c):
        a, b = s.get("start") or "", s.get("end") or ""
        if a and b and a <= end and b >= start:
            return True
    return False


def positive_2027(text):
    if not text or "2027" not in text:
        return False
    return "2027" in NEG_2027_RX.sub(" ", text)


def has_2027_link(c):
    if _sessions(c):
        return True
    return any(positive_2027(c.get(k) or "") for k in ("dates", "status_flag", "registration", "price_week", "price_note"))


def covers_february_2027(c):
    """True when a camp publishes February / Winter Break 2027 camp dates.

    Ignores February registration-open dates and December-only holiday camps.
    Classes are excluded even if a term runs through February.
    """
    if c.get("type") == "class":
        return False
    if _overlaps(c, FEB_START, FEB_END):
        return True
    text = " ".join(str(c.get(k) or "") for k in ("dates", "status_flag", "name", "category"))
    return bool(FEB_CAMP_RX.search(text))


def covers_spring_2027(c):
    if _overlaps(c, SPRING_START, SPRING_END):
        return True
    text = " ".join(str(c.get(k) or "") for k in ("dates", "status_flag"))
    if not SPRING_CAMP_RX.search(text):
        return False
    return bool(re.search(r"apr(?:il)?\.?\s*\d|2027", text, re.I))


def covers_summer_2027(c):
    if _overlaps(c, SUMMER_START, SUMMER_END):
        return True
    dates = c.get("dates") or ""
    if re.search(r"summer 2027.{0,40}(?:not|tba|coming|catalog)", dates, re.I):
        return bool(c.get("summer") and re.search(r"summer 2027.{0,20}(?:week|june|july|session)", dates, re.I))
    if c.get("summer"):
        return True
    return bool(re.search(r"summer 2027", dates, re.I))


def is_year_round(c):
    if c.get("type") == "class":
        return True
    return bool(YEAR_RX.search(c.get("dates") or ""))


def seasons_of(c):
    out = []
    if covers_summer_2027(c):
        out.append("summer")
    if covers_february_2027(c):
        out.append("feb")
    if covers_spring_2027(c):
        out.append("spring")
    if is_year_round(c):
        out.append("year")
    return out


def extended_care(c):
    return bool(c.get("before_care") or c.get("after_care"))


def open_2027(c):
    """Verified current 2027 registration. Future 'opens on DATE' claims do not match."""
    flag = c.get("status_flag") or ""
    reg = c.get("registration") or ""
    blob = f"{flag} {reg}"
    if re.search(r"no separate 2027 opening date", blob, re.I):
        return False
    if re.search(r"not labeled as 2027|dates are not labeled as 2027", blob, re.I):
        return False
    if not has_2027_link(c):
        return False
    cleaned = FUTURE_OPEN_RX.sub(" ", blob)
    if NOW_OPEN_RX.search(cleaned) or NOW_OPEN_RX.search(flag):
        return True
    # A posted open date that has already passed, plus a later check that the booking page loaded.
    checked = c.get("last_checked") or ""
    m = re.search(r"opens\s+(\d{1,2})/(\d{1,2})/(\d{2,4})", blob, re.I)
    if m and checked and re.search(r"booking page.{0,40}loaded", blob, re.I):
        yy = int(m.group(3)); yy += 2000 if yy < 100 else 0
        opened = f"{yy:04d}-{int(m.group(1)):02d}-{int(m.group(2)):02d}"
        return checked >= opened
    return False


def stamp(c):
    """Copy of a camp dict with computed filter fields for the browser."""
    d = dict(c)
    d["open_2027"] = open_2027(c)
    d["extended_care"] = extended_care(c)
    d["seasons"] = seasons_of(c)
    d["feb_2027"] = covers_february_2027(c)
    d["spring_2027"] = covers_spring_2027(c)
    d.update(offering.stamp_fields(c))
    return d


def feb_line(c):
    """Parent-facing February note from published dates only. Never attaches a missing year."""
    text = c.get("dates") or ""
    m = re.search(
        r"((?:February Break(?: Camp)?|Winter Break(?: Camp)?|Winter|February Fun Camp)[:\s]+"
        r"(?:February\s+)?(?:Feb(?:ruary)?\.?\s*)?\d{1,2}(?:st|nd|rd|th)?\s*[–\-]\s*"
        r"(?:Feb(?:ruary)?\.?\s*)?\d{1,2}(?:st|nd|rd|th)?(?:,?\s*2027)?)",
        text,
        re.I,
    )
    if m:
        bit = re.sub(r"\s+", " ", m.group(1)).strip()
        return f"February / winter break: {bit}"
    m = re.search(r"(Feb(?:ruary)?\.?\s*\d{1,2}(?:st|nd|rd|th)?\s*[–\-]\s*(?:Feb(?:ruary)?\.?\s*)?\d{1,2}(?:st|nd|rd|th)?(?:,?\s*2027)?)", text, re.I)
    if m:
        yr = "2027" if "2027" in text[max(0, m.start() - 40): m.end() + 12] or "2027" in m.group(1) else ""
        shown = m.group(1) + ("" if "2027" in m.group(1) or not yr else f", {yr}" if "2027" in text else "")
        # Never attach 2027 unless that year is already in the dates text near the match.
        if "2027" not in m.group(1) and "2027" in text:
            shown = f"{m.group(1)}, 2027"
        elif "2027" not in text:
            shown = m.group(1)
        return f"February / winter break: {shown}"
    if covers_february_2027(c):
        return "February / winter break dates listed on the provider page"
    return "February / winter break 2027 dates: not announced yet"


def in_cobb_nearby(c):
    return c.get("county") in ("cobb", "metro")
