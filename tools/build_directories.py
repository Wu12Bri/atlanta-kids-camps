#!/usr/bin/env python3
"""Build /parties/ and /events/ from parties.json and events.json. Facts are copied, not guessed."""
import html, json, os, re, sys
from urllib.parse import quote, urlparse
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(R, "tools"))
import build_landing as bl
e = bl.e
BASE = "https://atlantakidscamps.com"
INVITE = "https://akc-invites.atlantakidscamps.workers.dev/new"

def load(name):
    data = json.load(open(os.path.join(R, name)))
    blob = json.dumps(data).lower()
    if "gwinnett" in blob:
        raise SystemExit(f"{name} mentions Gwinnett")
    return data

def dollars(text):
    return [int(n.replace(",", "")) for n in re.findall(r"\$(\d{1,3}(?:,\d{3})+|\d+)", text or "")]

def under_300(price):
    nums = dollars(price)
    return bool(nums) and min(nums) < 300

def is_free(price):
    return (price or "").strip().lower() == "free"

def locality(city):
    city = (city or "").strip()
    m = re.match(r"^(.*?)\s*\((.*)\)\s*$", city)
    street, loc = None, city
    if m:
        loc, street = m.group(1).strip(), m.group(2).strip()
    return loc, street

def invite_q(kind, title, date, end=""):
    parts = [f"type={quote(kind)}", f"title={quote(title)}"]
    if date:
        parts.append("date=" + quote(date))
    if end and end != date:
        parts.append("end=" + quote(end))
    return INVITE + "?" + "&".join(parts)

def page_shell(title, desc, path, current, ld, body):
    url = BASE + path
    og = (f'<meta property="og:type" content="website"><meta property="og:title" content="{e(title)}">'
          f'<meta property="og:description" content="{e(desc)}"><meta property="og:url" content="{url}">'
          f'<meta property="og:image" content="{BASE}/og.png"><meta property="og:image:width" content="1200">'
          f'<meta property="og:image:height" content="630"><meta property="og:image:alt" content="Atlanta Kids Camps">'
          f'<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{e(title)}">'
          f'<meta name="twitter:description" content="{e(desc)}">')
    ld_txt = json.dumps(ld, ensure_ascii=False).replace("</", "<\\/")
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title><meta name="description" content="{e(desc)}"><link rel="canonical" href="{url}">
{og}
<link rel="icon" href="../og.svg"><link rel="stylesheet" href="../styles.css"><script src="../config.js"></script><script src="../stats.js" defer></script><script src="../addcal.js" defer></script>
<script type="application/ld+json">{ld_txt}</script></head><body><a class="skip" href="#main">Skip to content</a>
<header class="top"><div class="wrap nav"><a class="brand" href="../"><svg width="28" height="28" viewBox="0 0 28 28" aria-hidden="true"><circle cx="14" cy="14" r="13" fill="#f2a541"/><path d="M5 19 L11 10 L15 15 L18 11 L23 19Z" fill="#1f5f5b"/></svg><span>Atlanta Kids Camps</span></a>
{bl.nav_html("../", current)}</div></header><main id="main">
{body}
</main><footer class="foot"><div class="wrap"><p><strong>Affiliate disclosure:</strong> some links may earn us a commission at no extra cost to you, and “Featured” listings are paid placements that are always labeled. Neither affects the facts we publish. <a href="../privacy/">Privacy &amp; disclosures</a></p>
<p>Facts come from each provider’s public page on the last-checked date. Prices and dates change — always confirm with the provider. We don’t hold spots and we don’t email your guests.</p>
<p>© 2026 Atlanta Kids Camps · <a href="../featured/">List or feature your camp</a> · <a href="../sitemap.xml">Sitemap</a></p></div></footer></body></html>
'''

def addr(item):
    loc, street = locality(item.get("city") or "")
    out = {"@type": "PostalAddress", "addressLocality": loc, "addressRegion": "GA", "addressCountry": "US"}
    if street:
        out["streetAddress"] = street
    return out

def parties_page(rows):
    priced = [(min(dollars(p["price"])), max(dollars(p["price"])), p) for p in rows if dollars(p["price"])]
    lo, hi = min(priced)[0], max(x[1] for x in priced)
    lo_name = min(priced)[2]["name"]
    hi_row = max(priced, key=lambda x: x[1])[2]
    areas = sorted({p["area"] for p in rows})
    cats = sorted({p["category"] for p in rows})
    cards = []
    for p in rows:
        flag = "under" if under_300(p["price"]) else ""
        text = " ".join([p["name"], p["city"], p["area"], p["category"], p["ages"], p["price"], p["details"]])
        cards.append(
            f'<article class="card dir-card" id="{e(p["slug"])}" data-area="{e(p["area"])}" data-cat="{e(p["category"])}" data-under="{flag}" data-text="{e(text.lower())}">'
            f'<div class="badges"><span class="badge price">{e(p["price"] if len(p["price"]) < 42 else p["price"][:39] + "…")}</span>'
            f'<span class="badge">{e(p["area"])}</span></div>'
            f'<h3>{e(p["name"])}</h3>'
            f'<p class="meta">{e(p["category"])} · {e(p["city"])}</p>'
            f'<dl><dt>Price</dt><dd>{e(p["price"])}</dd><dt>Ages</dt><dd>{e(p["ages"])}</dd><dt>Details</dt><dd>{e(p["details"])}</dd></dl>'
            f'<p class="src"><a href="{e(p["source_url"])}" target="_blank" rel="noopener">Official venue page ↗</a> <span class="small">checked {e(p["last_checked"])}</span></p>'
            f'<div class="card-actions"><button type="button" class="btn sm add-cal" data-kind="party" data-slug="{e(p["slug"])}" data-camp="{e(p["name"])}">Add to your calendar</button>'
            f'<a class="btn ghost sm" href="{e(invite_q("party", p["name"], ""))}">Invite friends</a></div>'
            f'<p class="small">We don’t email anyone, and we don’t hold spots.</p></article>'
        )
    faq = [
        ("What birthday party prices are verified on this page?",
         f"Where a provider printed a dollar amount, the lowest figure in this list is ${lo:,} ({lo_name}). The highest printed package price is ${hi:,} ({hi_row['name']}). Venues marked “see provider page” do not have a number here."),
        ("Which places are included?",
         "Cobb County venues in Marietta, Smyrna, East Cobb and Kennesaw; North Fulton venues in Roswell, Johns Creek and Dunwoody; and Atlanta/DeKalb venues, including Decatur."),
        ("Are budget park pavilions included?",
         "Yes. Cobb County PARKS lists a $10 reservation fee ($15 for non-residents); unreserved pavilions are free to use first-come. The City of Marietta lists pavilion rates of $15–$23 per hour in a PDF marked Rev. 2020 and says to verify the current rate."),
        ("Can I save a party date and invite friends here?",
         "Add to your calendar saves a date you choose on your Atlanta Kids Camps account. Invite friends opens a link you share yourself. We don’t email anyone, and we don’t hold spots — book with the venue."),
    ]
    graph = [
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Atlanta Kids Camps", "item": BASE + "/"},
            {"@type": "ListItem", "position": 2, "name": "Birthday party venues", "item": BASE + "/parties/"}]},
        {"@type": "ItemList", "name": "Kids birthday party venues in Atlanta and Cobb County", "numberOfItems": len(rows),
         "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": p["name"], "url": BASE + "/parties/#" + p["slug"]} for i, p in enumerate(rows)]},
        {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]},
    ]
    for p in rows:
        biz = {"@type": "LocalBusiness", "name": p["name"], "url": p["source_url"], "description": p["details"],
               "address": addr(p), "areaServed": p["area"]}
        graph.append(biz)
    opts_area = "".join(f'<option>{e(a)}</option>' for a in areas)
    opts_cat = "".join(f'<option>{e(a)}</option>' for a in cats)
    faq_html = "".join(f"<details><summary>{e(q)}</summary><p>{e(a)}</p></details>" for q, a in faq)
    body = f'''<nav class="wrap crumbs" aria-label="Breadcrumb"><a href="../">Home</a> › <span aria-current="page">Birthday parties</span></nav>
<section class="hero slim"><div class="wrap"><p class="eyebrow">Verified venues · 2026–2027</p>
<h1>Kids birthday party venues in Atlanta, Marietta, Smyrna and Cobb County</h1>
<p class="lede">{len(rows)} venues whose own pages publish party prices or packages, from East Cobb and Roswell to Dunwoody and Decatur, including budget park pavilions. We copy the venue’s price, ages and details. We don’t hold spots.</p>
<p class="lp-actions"><a class="btn ghost" href="../events/">Kids events</a> <a class="btn ghost" href="../#camps">Summer camps</a></p></div></section>
<section class="wrap section"><form class="filters" id="dir-filters" onsubmit="return false">
<label>Search<input id="d-q" type="search" placeholder="Venue, city, or activity"></label>
<label>Area<select id="d-area"><option value="">All areas</option>{opts_area}</select></label>
<label>Category<select id="d-cat"><option value="">All categories</option>{opts_cat}</select></label>
<label class="chk"><input id="d-flag" type="checkbox"> Under $300</label>
</form><p id="d-count" class="small" aria-live="polite"></p>
<div class="grid" id="dir-grid">{"".join(cards)}</div>
<h2>Questions parents ask</h2><div class="prose">{faq_html}</div>
<p class="notice">We don’t email anyone, and we don’t hold spots — book with the venue. Prices were copied on the checked date and can change.</p>
</section>
<script>
(function(){{
  var cards=[].slice.call(document.querySelectorAll(".dir-card"));
  var q=document.getElementById("d-q"), area=document.getElementById("d-area"), cat=document.getElementById("d-cat"), flag=document.getElementById("d-flag"), n=document.getElementById("d-count");
  function go(){{
    var t=(q.value||"").trim().toLowerCase(), shown=0;
    cards.forEach(function(c){{
      var ok=(!t||c.getAttribute("data-text").indexOf(t)>-1)&&(!area.value||c.getAttribute("data-area")===area.value)&&(!cat.value||c.getAttribute("data-cat")===cat.value)&&(!flag.checked||c.getAttribute("data-under")==="under");
      c.hidden=!ok; if(ok) shown++;
    }});
    n.textContent=shown+" of "+cards.length+" venues";
  }}
  ["input","change"].forEach(function(ev){{ q.addEventListener(ev,go); area.addEventListener(ev,go); cat.addEventListener(ev,go); flag.addEventListener(ev,go); }});
  go();
}})();
</script>'''
    title = "Kids Birthday Party Venues in Atlanta, Marietta, Smyrna & Cobb County (2026–2027)"
    desc = f"{len(rows)} verified kids birthday party venues in Atlanta, Marietta, Smyrna, East Cobb, Roswell, Dunwoody and Decatur, from a ${lo} park pavilion fee to museum and zoo packages."
    return page_shell(title, desc, "/parties/", "parties", {"@context": "https://schema.org", "@graph": graph}, body), lo, hi

def events_page(rows):
    rows = sorted(rows, key=lambda r: (r["start_date"], r["name"]))
    areas = sorted({r["area"] for r in rows})
    cats = sorted({r["category"] for r in rows})
    cards = []
    for ev in rows:
        nye = ev["start_date"] == "2026-12-31"
        badges = f'<span class="badge">{e(ev["area"])}</span>'
        if nye:
            badges = '<span class="badge price">New Year’s Eve</span>' + badges
        if is_free(ev["price"]):
            badges += '<span class="badge ok">Free</span>'
        text = " ".join([ev["name"], ev["city"], ev["area"], ev["category"], ev["ages"], ev["dates"], ev["price"], ev["details"]]).lower()
        cards.append(
            f'<article class="card dir-card" id="{e(ev["slug"])}" data-area="{e(ev["area"])}" data-cat="{e(ev["category"])}" data-free="{"1" if is_free(ev["price"]) else ""}" data-text="{e(text)}">'
            f'<div class="badges">{badges}</div><h3>{e(ev["name"])}</h3>'
            f'<p class="meta">{e(ev["dates"])} · {e(ev["city"])}</p>'
            f'<dl><dt>Price</dt><dd>{e(ev["price"])}</dd><dt>Ages</dt><dd>{e(ev["ages"])}</dd><dt>Details</dt><dd>{e(ev["details"])}</dd></dl>'
            f'<p class="src"><a href="{e(ev["source_url"])}" target="_blank" rel="noopener">Official event page ↗</a> <span class="small">checked {e(ev["last_checked"])}</span></p>'
            f'<div class="card-actions"><button type="button" class="btn sm add-cal" data-kind="event" data-slug="{e(ev["slug"])}" data-camp="{e(ev["name"])}" data-start="{e(ev["start_date"])}" data-end="{e(ev["end_date"])}">Add to your calendar</button>'
            f'<a class="btn ghost sm" href="{e(invite_q("event", ev["name"], ev["start_date"], ev["end_date"]))}">Invite friends</a></div>'
            f'<p class="small">We don’t email anyone, and we don’t hold spots.</p></article>'
        )
    nye = [ev for ev in rows if ev["start_date"] == "2026-12-31"]
    faq = [
        ("Which kids’ New Year’s Eve events are verified for December 31, 2026?",
         "Children’s Museum of Atlanta lists New Year’s Bubble Bash with sessions at 9:30–11:30 a.m., 12:30–2:30 p.m. and 3:30–5:30 p.m. ($10 members / $25 non-members; the page says prices rise $5 on Saturday, Dec. 26). Zoo Atlanta lists Zoo Year’s Eve, 11 a.m.–4 p.m., included with general admission and free for Zoo Atlanta members and children under 3."),
        ("Which listed events are free?",
         "Marietta the Gathering on March 6, 2027 is listed as free. The Atlanta Science Festival says prices vary by event and that the Exploration Expo is free. Other listings are included with admission or name a fee."),
        ("What is verified for spring break 2027?",
         "Atlanta Botanical Garden lists Spring Break Family Fun Monday, April 5 through Friday, April 9, 2027, 10 a.m.–noon daily, free with garden admission."),
        ("Do you sell tickets or email my guests?",
         "No. We don’t hold spots and we don’t email anyone. Add to your calendar saves the verified dates on your account. Invite friends opens a link you share yourself. Buy tickets on the official page."),
    ]
    graph = [
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Atlanta Kids Camps", "item": BASE + "/"},
            {"@type": "ListItem", "position": 2, "name": "Kids events", "item": BASE + "/events/"}]},
        {"@type": "ItemList", "name": "Atlanta and Cobb County kids events, winter 2026 through spring 2027", "numberOfItems": len(rows),
         "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": ev["name"], "url": BASE + "/events/#" + ev["slug"]} for i, ev in enumerate(rows)]},
        {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]},
    ]
    for ev in rows:
        node = {
            "@type": "Event", "name": ev["name"], "startDate": ev["start_date"], "endDate": ev["end_date"],
            "eventAttendanceMode": "https://schema.org/OfflineEventAttendanceMode",
            "eventStatus": "https://schema.org/EventScheduled",
            "url": ev["source_url"], "description": ev["details"],
            "location": {"@type": "Place", "name": ev["city"], "address": addr(ev)},
        }
        if is_free(ev["price"]):
            node["isAccessibleForFree"] = True
        elif ev["price"] and not ev["price"].lower().startswith("see provider"):
            node["offers"] = {"@type": "Offer", "url": ev["source_url"], "priceCurrency": "USD", "description": ev["price"]}
        graph.append(node)
    opts_area = "".join(f'<option>{e(a)}</option>' for a in areas)
    opts_cat = "".join(f'<option>{e(a)}</option>' for a in cats)
    faq_html = "".join(f"<details><summary>{e(q)}</summary><p>{e(a)}</p></details>" for q, a in faq)
    nye_names = ", ".join(ev["name"] for ev in nye)
    body = f'''<nav class="wrap crumbs" aria-label="Breadcrumb"><a href="../">Home</a> › <span aria-current="page">Kids events</span></nav>
<section class="hero slim"><div class="wrap"><p class="eyebrow">Dec 26, 2026 – Apr 9, 2027</p>
<h1>Atlanta and Cobb County kids events and things to do</h1>
<p class="lede">{len(rows)} upcoming events copied from the organizer’s own page: New Year’s Eve 2026 ({e(nye_names)}), winter family days, and spring break and free community events. We don’t hold tickets.</p>
<p class="lp-actions"><a class="btn ghost" href="../parties/">Birthday party venues</a> <a class="btn ghost" href="../#camps">Summer camps</a></p></div></section>
<section class="wrap section"><form class="filters" id="dir-filters" onsubmit="return false">
<label>Search<input id="d-q" type="search" placeholder="Event, museum, or city"></label>
<label>Area<select id="d-area"><option value="">All areas</option>{opts_area}</select></label>
<label>Category<select id="d-cat"><option value="">All categories</option>{opts_cat}</select></label>
<label class="chk"><input id="d-flag" type="checkbox"> Free only</label>
</form><p id="d-count" class="small" aria-live="polite"></p>
<div class="grid" id="dir-grid">{"".join(cards)}</div>
<h2>Questions parents ask</h2><div class="prose">{faq_html}</div>
<p class="notice">We don’t email anyone, and we don’t hold spots — buy tickets or register on the official page. Dates were copied on the checked date.</p>
</section>
<script>
(function(){{
  var cards=[].slice.call(document.querySelectorAll(".dir-card"));
  var q=document.getElementById("d-q"), area=document.getElementById("d-area"), cat=document.getElementById("d-cat"), flag=document.getElementById("d-flag"), n=document.getElementById("d-count");
  function go(){{
    var t=(q.value||"").trim().toLowerCase(), shown=0;
    cards.forEach(function(c){{
      var ok=(!t||c.getAttribute("data-text").indexOf(t)>-1)&&(!area.value||c.getAttribute("data-area")===area.value)&&(!cat.value||c.getAttribute("data-cat")===cat.value)&&(!flag.checked||c.getAttribute("data-free")==="1");
      c.hidden=!ok; if(ok) shown++;
    }});
    n.textContent=shown+" of "+cards.length+" events";
  }}
  ["input","change"].forEach(function(ev){{ q.addEventListener(ev,go); area.addEventListener(ev,go); cat.addEventListener(ev,go); flag.addEventListener(ev,go); }});
  go();
}})();
</script>'''
    title = "Atlanta & Cobb County Kids Events & Things to Do (New Year’s Eve 2026, Winter & Spring 2027)"
    desc = f"{len(rows)} verified kids events from Dec 26, 2026 to Apr 9, 2027: New Year’s Eve in Atlanta, winter museum family days, and spring break and free community events in Cobb."
    return page_shell(title, desc, "/events/", "events", {"@context": "https://schema.org", "@graph": graph}, body)

def discover(prefix):
    return (f'<!--discover--><section class="wrap section" style="padding-top:10px;padding-bottom:0"><p class="small">'
            f'<a href="{prefix}events/">Kids events</a> — New Year’s Eve 2026, winter family days, and spring 2027, from each organizer’s page. '
            f'<a href="{prefix}parties/">Birthday party venues</a> — verified prices in Marietta, Smyrna, East Cobb, Roswell, Dunwoody and Decatur.'
            f'</p></section><!--/discover-->')

def upsert_discover(path, prefix):
    if not os.path.exists(path):
        return
    s = open(path).read()
    block = discover(prefix)
    if "<!--discover-->" in s:
        s = re.sub(r"<!--discover-->.*?<!--/discover-->", lambda m: block, s, flags=re.S)
    elif "<!--nextdl-->" in s:
        s = s.replace("<!--nextdl-->", block + "<!--nextdl-->", 1)
    elif '<div id="grid"' in s:
        s = s.replace('<div id="grid"', block + '<div id="grid"', 1)
    open(path, "w").write(s)

def touch_indexes():
    sp = os.path.join(R, "sitemap.xml")
    s = open(sp).read()
    for loc in ("/parties/", "/events/"):
        url = f"<url><loc>{BASE}{loc}</loc><lastmod>2026-12-17</lastmod></url>"
        if loc not in s:
            s = s.replace("</urlset>", url + "</urlset>")
    for name in ("parties.json", "events.json"):
        url = f"<url><loc>{BASE}/{name}</loc><lastmod>2026-12-17</lastmod></url>"
        if f"/{name}" not in s:
            s = s.replace("</urlset>", url + "</urlset>")
    open(sp, "w").write(s)
    lp = os.path.join(R, "llms.txt")
    s = open(lp).read()
    sec = ("## Events and birthday parties\n"
           f"- [Kids events, New Year’s Eve 2026 through spring 2027]({BASE}/events/): 14 verified upcoming events (Dec 26, 2026–Apr 9, 2027), each linked to the organizer. Machine-readable: {BASE}/events.json\n"
           f"- [Kids birthday party venues]({BASE}/parties/): 20 verified venues in Atlanta, Marietta, Smyrna, East Cobb, Roswell, Dunwoody and Decatur. Machine-readable: {BASE}/parties.json\n")
    if "## Events and birthday parties" in s:
        s = re.sub(r"## Events and birthday parties\n(?:- .*\n)+", sec, s)
    else:
        s = s.replace("## Town pages", sec + "\n## Town pages", 1)
    open(lp, "w").write(s)

def build():
    parties, events = load("parties.json"), load("events.json")
    if len(parties) != 20 or len(events) != 14:
        raise SystemExit(f"expected 20 parties and 14 events, got {len(parties)} and {len(events)}")
    os.makedirs(os.path.join(R, "parties"), exist_ok=True)
    os.makedirs(os.path.join(R, "events"), exist_ok=True)
    html_p, lo, hi = parties_page(parties)
    open(os.path.join(R, "parties", "index.html"), "w").write(html_p)
    open(os.path.join(R, "events", "index.html"), "w").write(events_page(events))
    upsert_discover(os.path.join(R, "index.html"), "")
    upsert_discover(os.path.join(R, "cobb", "index.html"), "../")
    touch_indexes()
    # JSON-LD must parse.
    for folder in ("parties", "events"):
        text = open(os.path.join(R, folder, "index.html")).read()
        for m in re.finditer(r'<script type="application/ld\+json">(.*?)</script>', text, re.S):
            json.loads(m.group(1))
    print(f"parties: {len(parties)} (priced span ${lo}–${hi}); events: {len(events)}")

if __name__ == "__main__":
    build()
