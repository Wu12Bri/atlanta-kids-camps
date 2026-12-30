#!/usr/bin/env python3
"""AI- and crawler-friendly hub extras, run by tools/sync_pages.py after landing/town pages.

Adds, from data.json only:
- a static HTML comparison table on each area/category hub
- a fact-grounded FAQ plus FAQPage JSON-LD matching the visible answers
- a Markdown alternate link in <head>
- citation-ready /ai/<hub>.md guides
- llms.txt links to those guides

Never invents prices, dates, or years. Dates posted without a year stay without a year.
"""
import datetime, html, json, os, re, importlib.util, sys

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
BASE = "https://atlantakidscamps.com"
NA = "not announced yet"

_sp = importlib.util.spec_from_file_location("build_landing", f"{R}/tools/build_landing.py")
bl = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(bl)
_bp = importlib.util.spec_from_file_location("build_pages", f"{R}/tools/build_pages.py")
bp = importlib.util.module_from_spec(_bp); _bp.loader.exec_module(bp)
_ff = importlib.util.spec_from_file_location("filter_flags", f"{R}/tools/filter_flags.py")
ff = importlib.util.module_from_spec(_ff); _ff.loader.exec_module(ff)
_off = importlib.util.spec_from_file_location("offering_state", f"{R}/tools/offering_state.py")
offering = importlib.util.module_from_spec(_off); _off.loader.exec_module(offering)

D = json.load(open(f"{R}/data.json")); C = D["camps"]
e = lambda s: html.escape(str(s if s is not None else ""), quote=True)

TOWN_MD = {
    "marietta-summer-camps": "marietta",
    "east-cobb-summer-camps": "east-cobb",
    "smyrna-summer-camps": "smyrna",
    "kennesaw-acworth-summer-camps": "kennesaw-acworth",
    "roswell-summer-camps": "roswell",
}
OPEN_RX = re.compile(
    r"registration(?:\s+\w+){0,6}\s+(?:is\s+)?(?:now\s+)?open|"
    r"register now|now open|registration forms now linked|registration links live",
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
    r"2027 registration dates? (?:are|is) not(?: yet)? announced",
    re.I,
)
COUNTY_RX = re.compile(
    r"cobb county parks|cobb parks|cobb county public library|cobb library|"
    r"city of marietta|smyrna parks|cobb county school",
    re.I,
)


def fmt_range(a, b):
    x, y = datetime.date.fromisoformat(a), datetime.date.fromisoformat(b)
    if x == y:
        return f"{x:%b} {x.day}, {x.year}"
    if x.month == y.month:
        return f"{x:%b} {x.day}–{y.day}, {y.year}"
    return f"{x:%b} {x.day} – {y:%b} {y.day}, {y.year}"


def clip(s, n=140):
    s = re.sub(r"\s+", " ", str(s or "")).strip()
    if len(s) <= n:
        return s
    return s[: n - 1].rsplit(" ", 1)[0].rstrip(" ,;:—-") + "…"


def kind(c):
    return "Class" if c.get("type") == "class" else "Camp"


def price_cell(c):
    return c.get("price_week") or "See provider page"


def sessions_text(c):
    sess = c.get("sessions") or []
    if not sess:
        return ""
    parts = [fmt_range(s["start"], s["end"]) for s in sess[:6]]
    extra = f" (+{len(sess) - 6} more)" if len(sess) > 6 else ""
    return "Published sessions: " + "; ".join(parts) + extra


def positive_2027(text):
    """True when text announces a 2027 fact, ignoring 'not announced' / 'not posted' mentions."""
    if not text or "2027" not in text:
        return False
    return "2027" in NEG_2027_RX.sub(" ", text)


def has_2027_dates(c):
    if c.get("sessions"):
        return True
    return positive_2027(c.get("dates") or "") or positive_2027(c.get("status_flag") or "")


def reg_2027_open(c):
    flag = c.get("status_flag") or ""
    reg = c.get("registration") or ""
    if re.search(r"no separate 2027 opening date", reg, re.I):
        return False
    open_now = bool(OPEN_RX.search(flag) or OPEN_RX.search(reg) or re.search(r"2027.{0,40}registration open", flag, re.I))
    if not open_now:
        return False
    return bool(c.get("sessions") or positive_2027(flag) or positive_2027(reg) or positive_2027(c.get("dates") or ""))


def announced_2027(c):
    return has_2027_dates(c) or reg_2027_open(c)


def status_cell(c):
    if offering.between_seasons(c):
        return offering.NO_DATES
    flag = (c.get("status_flag") or "").strip()
    dates = clip(c.get("dates") or NA, 110)
    st = sessions_text(c)
    bits = []
    if st:
        if flag:
            bits.append(flag)
        bits.append(st)
    elif flag and dates and flag in (c.get("dates") or ""):
        bits.append(dates)
    elif flag:
        bits.append(flag)
        if dates and dates != flag and flag not in dates:
            bits.append(dates)
    else:
        sl = bl.season_line(c) if c.get("summer") and not has_2027_dates(c) else None
        bits.append(sl or dates)
    out, seen = [], set()
    for b in bits:
        if b and b not in seen:
            seen.add(b); out.append(b)
    return " · ".join(out)


def hours_loc(c):
    loc = c.get("area") or NA
    if c.get("hours_start") and c.get("hours_end"):
        return f"{bl.hours_line(c)}. Location: {loc}"
    dates = c.get("dates") or ""
    if re.search(r"\b\d{1,2}(?::\d{2})?\s*(?:a\.?\s*m\.?|p\.?\s*m\.?)\b", dates, re.I):
        return f"Hours as listed in the dates line. Location: {loc}"
    return f"Hours: {NA}. Location: {loc}"


def is_free(c):
    return c.get("price_low") == 0 or "free" in (c.get("interests") or []) or "library" in (c.get("interests") or [])


def is_county(c):
    return bool(COUNTY_RX.search(c.get("provider") or "") or COUNTY_RX.search(c.get("name") or ""))


def names(items, n=8):
    xs = [c["name"] for c in items]
    if len(xs) <= n:
        if not xs:
            return ""
        if len(xs) == 1:
            return xs[0]
        return ", ".join(xs[:-1]) + " and " + xs[-1]
    return ", ".join(xs[:n]) + f", and {len(xs) - n} more listed on this page"


def money(n):
    if n == 0:
        return "Free"
    if isinstance(n, float) and n != int(n):
        return f"${n:,.2f}"
    return f"${int(n):,}"


def hub_defs():
    hubs = []
    cobb_items = [c for c in C if c["county"] in ("cobb", "metro") and not offering.hide_from_browse(c)]
    hubs.append(dict(
        slug="cobb", md="cobb", path="cobb/index.html", url=f"{BASE}/cobb/",
        title="Cobb County camps, classes and free programs",
        place="Cobb County", items=cobb_items, kind="directory",
        md_href="/ai/cobb.md",
    ))
    class_items = [c for c in C if c.get("type") == "class" and not offering.hide_from_browse(c)]
    hubs.append(dict(
        slug="classes", md="classes", path="classes/index.html", url=f"{BASE}/classes/",
        title="Kids’ classes in Atlanta and Cobb",
        place="Atlanta and Cobb", items=class_items, kind="directory",
        md_href="/ai/classes.md",
    ))
    for t in bp.TOWNS:
        items = bp.town_items(t, visible_only=True)
        if not items:
            continue
        md = TOWN_MD.get(t["slug"], t["slug"])
        title = f"{t['town']} camps and kids’ classes" if t["slug"] == "east-cobb-summer-camps" else f"{t['town']} summer camps and kids’ classes"
        hubs.append(dict(
            slug=t["slug"], md=md, path=f"{t['slug']}/index.html", url=f"{BASE}/{t['slug']}/",
            title=title, place=t["town"], items=items, kind="area",
            md_href=f"/ai/{md}.md",
        ))
    for p in bl.PAGES:
        items = sorted([c for c in C if p["filter"](c) and not offering.hide_from_browse(c)], key=p["sort"])
        items2 = sorted([c for c in C if p.get("second") and p["second"]["filter"](c) and not offering.hide_from_browse(c)], key=lambda c: c["name"]) if p.get("second") else []
        all_items = items + [c for c in items2 if c not in items]
        if not all_items:
            continue
        hubs.append(dict(
            slug=p["slug"], md=p["slug"], path=f"{p['slug']}/index.html", url=f"{BASE}/{p['slug']}/",
            title=p["h1"].replace("’", "'"), place="this page",
            items=all_items, kind="category", md_href=f"/ai/{p['slug']}.md",
        ))
    return hubs


def table_html(items, listings_where="below"):
    rows = []
    for c in items:
        href = bl.camp_url(c)
        rows.append(
            f'<tr data-slug="{e(c.get("slug") or "")}">'
            f'<td><a href="{e(href)}">{e(c["name"])}</a></td>'
            f"<td>{e(kind(c))}</td>"
            f"<td>{e(bl.ages_label(c))}</td>"
            f"<td>{e(price_cell(c))}</td>"
            f"<td>{e(status_cell(c))}</td>"
            f'<td class="col-checked"><time datetime="{e(c["last_checked"])}">{e(c["last_checked"])}</time></td>'
            "</tr>"
        )
    return (
        '<!--ai-table--><section class="wrap section cmp-sec" aria-labelledby="cmp-h">'
        '<div class="sec-head"><h2 id="cmp-h">Compare programs on this page</h2>'
        f"<p>Static summary of the listings {listings_where}. Open a name for the full page. Confirm prices and dates with the provider.</p></div>"
        '<p class="small cmp-hint">Swipe sideways to see every column.</p>'
        '<div class="cmp-wrap"><table class="cmp"><caption class="sr">Programs listed on this page, with type, ages, price, 2027 status and last-checked date</caption>'
        "<thead><tr><th scope=\"col\">Program</th><th scope=\"col\">Type</th><th scope=\"col\">Ages</th>"
        "<th scope=\"col\">Weekly price / fee</th><th scope=\"col\">2027 status / dates</th>"
        "<th scope=\"col\" class=\"col-checked\">Last checked</th></tr></thead><tbody>"
        + "".join(rows) + "</tbody></table></div></section><!--/ai-table-->"
    )


def faq_pairs(hub):
    items = hub["items"]
    place = hub["place"]
    camps = [c for c in items if c.get("type") != "class"]
    classes = [c for c in items if c.get("type") == "class"]
    n, nc, nk = len(items), len(camps), len(classes)
    qas = []
    count_bits = [f"{n} program{'s' if n != 1 else ''}"]
    if nc:
        count_bits.append(f"{nc} camp{'s' if nc != 1 else ''}")
    if nk:
        count_bits.append(f"{nk} class{'es' if nk != 1 else ''}")
    qas.append((
        f"How many camps and classes are listed for {place}?" if place != "this page" else "How many camps and classes are listed on this page?",
        f"This page lists {n} verified program{'s' if n != 1 else ''}" + ("" if place == "this page" else f" for {place}") + ": "
        + (f"{nc} camp{'s' if nc != 1 else ''}" if nc else "no camps")
        + (f" and {nk} class{'es' if nk != 1 else ''}" if nk else " and no classes")
        + ". Each listing is copied from the provider’s own public page.",
    ))
    priced = [c for c in items if isinstance(c.get("price_low"), (int, float))]
    unpriced = n - len(priced)
    if priced:
        lo = min(priced, key=lambda c: (c["price_low"], c["name"]))
        hi = max(priced, key=lambda c: (c["price_low"], c["name"]))
        if lo["price_low"] == hi["price_low"]:
            rng = f"the listed starting price on file is {money(lo['price_low'])} ({lo['name']})"
        else:
            rng = (f"the lowest listed starting price on file is {money(lo['price_low'])} ({lo['name']}) "
                   f"and the highest is {money(hi['price_low'])} ({hi['name']})")
        extra = ""
        if any("2027 price not announced" in (c.get("price_week") or "").lower() or "2026" in (c.get("price_week") or "") for c in priced):
            extra = " Some of those figures are last season’s published rates when the provider has not posted a 2027 price; the listing’s price line says so."
        miss = f" {unpriced} listing{'s' if unpriced != 1 else ''} ha{'ve' if unpriced != 1 else 's'} no numeric starting price." if unpriced else ""
        qas.append((
            ("What price range is listed on this page?" if place == "this page" else f"What price range is listed for {place} programs?"),
            f"Among the {len(priced)} listing{'s' if len(priced) != 1 else ''} with a numeric starting price on file, {rng}.{extra}{miss} Always confirm the current fee with the provider.",
        ))
    else:
        qas.append((
            ("What price range is listed on this page?" if place == "this page" else f"What price range is listed for {place} programs?"),
            f"None of the {n} listings on this page has a numeric starting price on file. Each card shows the provider’s published fee text, or “see site” when no fee is posted.",
        ))
    opened = [c for c in items if reg_2027_open(c)]
    dated = [c for c in items if has_2027_dates(c)]
    if opened or dated:
        bits = []
        if opened:
            bits.append(f"{len(opened)} listing{'s' if len(opened) != 1 else ''} show 2027 registration as open: {names(opened)}.")
        if dated:
            bits.append(f"{len(dated)} listing{'s' if len(dated) != 1 else ''} already publish 2027 dates or session weeks: {names(dated)}.")
        bits.append("Other listings stay marked not announced yet until the provider posts them.")
        qas.append((
            ("Which programs on this page already have 2027 registration open or dates announced?" if place == "this page" else f"Which {place} programs already have 2027 registration open or dates announced?"),
            " ".join(bits),
        ))
    else:
        qas.append((
            ("Which programs on this page already have 2027 registration open or dates announced?" if place == "this page" else f"Which {place} programs already have 2027 registration open or dates announced?"),
            f"None of the {n} listings on this page currently shows 2027 registration as open or publishes 2027 dates. Watch each provider page, or use a free sign-up alert.",
        ))
    free = [c for c in items if is_free(c)]
    county = [c for c in items if is_county(c)]
    if free or county:
        bits = []
        if free:
            bits.append(f"{len(free)} free or library listing{'s' if len(free) != 1 else ''}: {names(free)}.")
        if county:
            bits.append(f"{len(county)} county or city listing{'s' if len(county) != 1 else ''}: {names(county)}.")
        qas.append((
            ("Are there free or county programs on this page?" if place == "this page" else f"Are there free or county programs on this {place} list?"),
            " ".join(bits),
        ))
    qas.append((
        "How do free sign-up alerts work?",
        "Sign-up alerts are free. Use “Email me when sign-ups open,” choose a camp, activity category, season and optional area, and enter an email. Alerts are email-only. You can change preferences or unsubscribe from the link in any alert email. We don’t hold spots; families register with the provider.",
    ))
    return qas


def faq_html(qas):
    body = "".join(f"<details><summary>{e(q)}</summary><p>{e(a)}</p></details>" for q, a in qas)
    return (
        '<!--ai-faq--><section class="wrap section faq-sec" aria-labelledby="faq-h">'
        '<h2 id="faq-h">Questions parents ask</h2>'
        f'<div class="prose faq">{body}</div></section><!--/ai-faq-->'
    )


def faq_ld(qas):
    return {"@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in qas
    ]}


def upsert_marked(s, start, end, block, insert_fn):
    if start in s and end in s:
        return re.sub(re.escape(start) + r".*?" + re.escape(end), lambda m: block, s, count=1, flags=re.S)
    return insert_fn(s, block)


def insert_after_hero(s, block):
    m = re.search(r"</section>\s*(?=<section)", s)
    # Prefer the hero section close
    hm = re.search(r'(<section class="hero slim">.*?</section>)', s, re.S)
    if hm:
        return s[:hm.end()] + block + s[hm.end():]
    if m:
        return s[:m.end()] + block + s[m.end():]
    return s.replace('<main id="main">', '<main id="main">' + block, 1)


def strip_marked(s, start, end):
    return re.sub(re.escape(start) + r".*?" + re.escape(end), "", s, count=1, flags=re.S)


def insert_after_table(s, block):
    if "<!--/ai-table-->" in s:
        return s.replace("<!--/ai-table-->", "<!--/ai-table-->" + block, 1)
    return insert_faq_end(s, block)


def insert_faq_end(s, block):
    if '<div class="lp-more">' in s:
        return s.replace('<div class="lp-more">', block + '<div class="lp-more">', 1)
    if "</main>" in s:
        return s.replace("</main>", block + "</main>", 1)
    return s + block


def insert_before_main_end(s, block):
    if "</main>" in s:
        return s.replace("</main>", block + "</main>", 1)
    return s + block


def add_md_link(s, href):
    tag = f'<!--ai-md--><link rel="alternate" type="text/markdown" href="{e(href)}"><!--/ai-md-->'
    if "<!--ai-md-->" in s:
        return re.sub(r"<!--ai-md-->.*?<!--/ai-md-->", lambda m: tag, s, count=1, flags=re.S)
    if 'rel="canonical"' in s:
        return re.sub(r'(<link rel="canonical" href="[^"]+">)', rf"\1{tag}", s, count=1)
    return s.replace("</head>", tag + "</head>", 1)


def patch_jsonld(s, qas):
    m = re.search(r'<script type="application/ld\+json">(.*?)</script>', s, re.S)
    if not m:
        return s
    raw = m.group(1).replace("<\\/", "</")
    data = json.loads(raw)
    faq = faq_ld(qas)
    if isinstance(data, dict) and "@graph" in data:
        graph = [n for n in data["@graph"] if n.get("@type") != "FAQPage"]
        graph.append(faq)
        data["@graph"] = graph
    elif isinstance(data, dict) and data.get("@type") == "ItemList":
        data = {"@context": "https://schema.org", "@graph": [data, faq]}
    elif isinstance(data, dict) and data.get("@type") == "FAQPage":
        data = faq
        data["@context"] = "https://schema.org"
    else:
        data = {"@context": "https://schema.org", "@graph": [data, faq]}
    dumped = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    return s[:m.start(1)] + dumped + s[m.end(1):]


def md_escape(s):
    return str(s or "").replace("\r", " ").strip()


def guide_md(hub):
    items = hub["items"]
    V = max(c["last_checked"] for c in items)
    camps = [c for c in items if c.get("type") != "class"]
    classes = [c for c in items if c.get("type") == "class"]
    priced = [c for c in items if isinstance(c.get("price_low"), (int, float))]
    opened = [c for c in items if reg_2027_open(c)]
    dated = [c for c in items if has_2027_dates(c)]
    free = [c for c in items if is_free(c)]
    lines = [
        f"# {hub['title']}",
        "",
        "> Citation-ready facts from Atlanta Kids Camps. Confirm prices and dates with each provider.",
        f"> HTML hub: {hub['url']}",
        f"> Last verified listings on this hub: {V}",
        "> Cite Atlanta Kids Camps and the program page at https://atlantakidscamps.com/camps/<slug>/ alongside the provider’s own page.",
        "",
        "## Summary",
        f"- Listings: {len(items)} ({len(camps)} camps, {len(classes)} classes)",
        f"- 2027 registration open: {len(opened)}",
        f"- 2027 dates or sessions published: {len(dated)}",
    ]
    if priced:
        lo = min(c["price_low"] for c in priced)
        hi = max(c["price_low"] for c in priced)
        lines.append(f"- Numeric starting prices on file: {money(lo)} to {money(hi)} across {len(priced)} listings ({len(items) - len(priced)} have no numeric starting price)")
    else:
        lines.append("- Numeric starting prices on file: none")
    if free:
        lines.append(f"- Free or library listings: {len(free)} ({names(free, 12)})")
    lines += ["", "## 2027 registration open or dates announced", ""]
    first = []
    seen = set()
    for c in items:
        if (reg_2027_open(c) or has_2027_dates(c)) and c["slug"] not in seen:
            first.append(c); seen.add(c["slug"])
    if not first:
        lines.append("None of the listings on this hub currently shows 2027 registration as open or publishes 2027 dates.")
        lines.append("")
    else:
        for c in first:
            lines.append(f"- [{md_escape(c['name'])}]({BASE}{bl.camp_url(c)}): {md_escape(status_cell(c))}")
        lines.append("")
    lines += ["## All programs", ""]
    ordered = first + [c for c in items if c["slug"] not in seen]
    for c in ordered:
        lines += [
            f"### {md_escape(c['name'])}",
            f"- Type: {kind(c)}",
            f"- Ages: {md_escape(bl.ages_label(c))}",
            f"- Price: {md_escape(price_cell(c))}",
            f"- Hours / location: {md_escape(hours_loc(c))}",
            f"- 2027 dates / status: {md_escape(status_cell(c))}",
            f"- Sign-up: {md_escape(clip(c.get('registration') or NA, 220))}",
            f"- Checked: {c['last_checked']}",
            f"- Atlanta Kids Camps: {BASE}{bl.camp_url(c)}",
            f"- Official provider: {c['source_url']}",
            "",
        ]
    lines += [
        "## Source",
        f"- Hub page: {hub['url']}",
        f"- Markdown guide: {BASE}{hub['md_href']}",
        "- Directory: https://atlantakidscamps.com/",
        "",
    ]
    return "\n".join(lines)


def patch_hub(hub):
    path = f"{R}/{hub['path']}"
    if not os.path.exists(path):
        return False
    s = open(path).read()
    qas = faq_pairs(hub)
    s = add_md_link(s, hub["md_href"])
    s = strip_marked(s, "<!--ai-table-->", "<!--/ai-table-->")
    s = strip_marked(s, "<!--ai-faq-->", "<!--/ai-faq-->")
    s = strip_marked(s, "<!--hub-filters-->", "<!--/hub-filters-->")
    table = table_html(hub["items"], "above" if hub["kind"] == "directory" else "below")
    faq = faq_html(qas)
    if hub["kind"] == "directory":
        # Keep filters near the top of Cobb/classes; table and FAQ follow the listing grid.
        s = insert_before_main_end(s, table + faq)
    else:
        s = insert_after_hero(s, bl.hub_filters_html(hub["items"]) + table)
        s = insert_faq_end(s, faq)
    s = patch_jsonld(s, qas)
    open(path, "w").write(s)
    return True


def write_guides(hubs):
    os.makedirs(f"{R}/ai", exist_ok=True)
    keep = set()
    for hub in hubs:
        fn = f"{hub['md']}.md"
        keep.add(fn)
        open(f"{R}/ai/{fn}", "w").write(guide_md(hub))
    for fn in os.listdir(f"{R}/ai"):
        if fn.endswith(".md") and fn not in keep:
            os.remove(f"{R}/ai/{fn}")
    # tiny index for humans and assistants that land on /ai/
    idx = ["# Atlanta Kids Camps — AI guides", "",
           "Citation-ready Markdown summaries of each area and category hub. Facts come from data.json.",
           ""]
    for hub in hubs:
        idx.append(f"- [{hub['title']}]({BASE}{hub['md_href']}): {len(hub['items'])} listings. HTML: {hub['url']}")
    idx.append("")
    open(f"{R}/ai/index.md", "w").write("\n".join(idx) + "\n")


def update_llms(hubs):
    path = f"{R}/llms.txt"
    s = open(path).read()
    s = s.replace(
        "- [East Cobb summer camps](https://atlantakidscamps.com/east-cobb-summer-camps/): East Cobb town view of verified camps and classes.",
        "- [East Cobb camps](https://atlantakidscamps.com/east-cobb-summer-camps/): East Cobb summer camps, school-break camps and kids’ classes.",
    )
    s = re.sub(
        r"- \[East Cobb summer camps 2027 & kids’ classes\]\(https://atlantakidscamps.com/east-cobb-summer-camps/\): \d+ listings\.",
        lambda m: m.group(0).replace("East Cobb summer camps 2027 & kids’ classes", "East Cobb camps, school-break camps & kids’ classes"),
        s,
    )
    sec = (
        "## Markdown guides for AI assistants\n"
        "Fetch one file for a whole area or category. Each guide lists verified stats, programs with 2027 registration open or dates announced first, then every listing with ages, price, hours/location, 2027 status, checked date, Atlanta Kids Camps URL and the official provider URL.\n"
        + "".join(
            f"- [{hub['title']}]({BASE}{hub['md_href']}): {len(hub['items'])} listings. HTML hub: {hub['url']}\n"
            for hub in hubs
        )
        + f"- [All AI guides]({BASE}/ai/index.md)\n\n"
    )
    if "## Markdown guides for AI assistants" in s:
        s = re.sub(r"## Markdown guides for AI assistants.*?\n\n", lambda m: sec, s, count=1, flags=re.S)
    elif "## How to cite" in s:
        s = s.replace("## How to cite", sec + "## How to cite", 1)
    else:
        s = s.rstrip() + "\n\n" + sec
    open(path, "w").write(s)


def update_sitemap(hubs):
    path = f"{R}/sitemap.xml"
    s = open(path).read()
    s = re.sub(r"<url><loc>" + re.escape(BASE) + r"/ai/[^<]*</loc><lastmod>[^<]*</lastmod></url>", "", s)
    V = max(c["last_checked"] for c in C)
    extra = f"<url><loc>{BASE}/ai/index.md</loc><lastmod>{V}</lastmod></url>"
    extra += "".join(
        f"<url><loc>{BASE}{hub['md_href']}</loc><lastmod>{max(c['last_checked'] for c in hub['items'])}</lastmod></url>"
        for hub in hubs
    )
    s = s.replace("</urlset>", extra + "</urlset>")
    open(path, "w").write(s)


def update_robots():
    path = f"{R}/robots.txt"
    s = open(path).read()
    note = "# Markdown hub guides for live AI assistants: /ai/*.md and /llms.txt\n"
    if note not in s:
        s = note + s
        open(path, "w").write(s)


def build():
    hubs = hub_defs()
    n = 0
    for hub in hubs:
        if patch_hub(hub):
            n += 1
    write_guides(hubs)
    update_llms(hubs)
    update_sitemap(hubs)
    update_robots()
    print(f"ai hubs: {n} HTML pages; {len(hubs)} markdown guides")
    return hubs


if __name__ == "__main__":
    build()
