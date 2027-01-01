"""Sync generated bits of the live pages from data.json WITHOUT touching anything else.

Use this (not tools/build.py, which is an older full-page template that would strip
the stats beacon, AI-friendly robots.txt and the newer alert dialog).

Also runs tools/build_landing.py (search landing pages). Updates: camps.embedded.js, filter form + chips, ItemList JSON-LD, deadlines list,
free list, Cobb dialog (copied from home), counts/dates in footer, Cobb lede,
llms.txt, robots.txt and sitemap lastmod. Then tools/ai_hubs.py adds static comparison
tables, fact-grounded FAQs, Markdown hub guides and llms.txt links to those guides.
"""
import json, html, os, re
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = json.load(open(f"{R}/data.json")); C = D["camps"]
import importlib.util as _ilu
_ff_sp = _ilu.spec_from_file_location("filter_flags", f"{R}/tools/filter_flags.py")
_ff = _ilu.module_from_spec(_ff_sp); _ff_sp.loader.exec_module(_ff)
# "Latest check" is computed from the listings themselves (newest last_checked), never hardcoded.
V = max(c["last_checked"] for c in C)
if D["meta"].get("verified_date") != V:
    D["meta"]["verified_date"] = V
    open(f"{R}/data.json", "w").write(json.dumps(D, ensure_ascii=False, indent=1))
import subprocess, sys
import importlib.util; sys.dont_write_bytecode = True
def _load(name):
    sp = importlib.util.spec_from_file_location(name, f"{R}/tools/{name}.py"); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m
# Stable per-camp page slugs (/camps/<slug>/): assigned once, kept even if a name is edited later.
_bl0 = _load("build_landing")
_used = {c["slug"] for c in C if c.get("slug")}; _chg = False
for c in C:
    if not c.get("slug"):
        base = _bl0.slugify(c["name"]) or "camp"; sl = base; n = 2
        while sl in _used: sl = f"{base}-{n}"; n += 1
        c["slug"] = sl; _used.add(sl); _chg = True
assert len({c["slug"] for c in C}) == len(C), "duplicate camp slugs in data.json"
if _chg: open(f"{R}/data.json", "w").write(json.dumps(D, ensure_ascii=False, indent=1))
sys.path.insert(0, f"{R}/tools")
import offering_state as _offering
_off_chg = False
for c in C:
    if _offering.apply_data_fields(c):
        _off_chg = True
if _off_chg:
    open(f"{R}/data.json", "w").write(json.dumps(D, ensure_ascii=False, indent=1))
ages_label, flag_html, camp_url = _bl0.ages_label, _bl0.flag_html, _bl0.camp_url
if subprocess.run([sys.executable, f"{R}/tools/check_weekdays.py"]).returncode:
    sys.exit("weekday labels in data.json are wrong; fix them before syncing")
BASE = "https://atlantakidscamps.com"
INTERESTS = D["meta"]["interest_tags"]; COUNTY = D["meta"]["county_codes"]
e = lambda s: html.escape(str(s if s is not None else ""), quote=True)

open(f"{R}/camps.embedded.js", "w").write("window.CAMPS=" + json.dumps([_ff.stamp(c) for c in C], ensure_ascii=False) + ";")

ORDER = ["outdoor","ninja","tennis","farm","horse","nature","garden","survival","trades","unusual","art","theatre","music","dance","swim","sports","gym","stem","day","break","after","library","free"]
def filters(home, page="home"):
    opts = '<option value="all">All interests</option>' + "".join(f'<option value="{k}">{e(INTERESTS[k] if k!="free" else "Free programs")}</option>' for k in ORDER)
    ages = '<option value="">Any age</option><option value="0">Under 1</option>' + "".join(f'<option value="{i}">{i}</option>' for i in range(1, 19))
    area = ('<label>Area<select id="area"><option value="all">All areas</option>' + "".join(f'<option value="{k}">{e(v)}</option>' for k, v in COUNTY.items() if k != "metro") + '</select></label>') if home else ""
    # "All types" stays short enough that the closed select does not clip to "Camps & clas…".
    typ = "" if page == "classes" else '<label>Type<select id="type"><option value="all">All types</option><option value="camp">Camps</option><option value="class">Classes</option></select></label>\n'
    season = ('<label>Season / break<select id="season"><option value="all">All seasons</option>'
              '<option value="summer">Summer 2027</option><option value="feb">February / Winter Break</option>'
              '<option value="spring">Spring Break</option><option value="year">Year-round / Classes</option></select></label>\n')
    chips = [("outdoor","Outdoor & adventure"),("tennis","Tennis"),("farm","Farm & animals"),("horse","Horses"),("nature","Nature"),("unusual","Unusual & offbeat"),("ninja","Ninja & parkour"),("theatre","Theater"),("art","Art"),("music","Rock band"),("swim","Swim"),("dance","Dance"),("stem","LEGO / STEM"),("free","Free")]
    return ('<form class="filters" id="filters" role="search" aria-label="Filter programs" onsubmit="return false"><label>Search<input id="q" type="search" placeholder="Tennis, farm, swim, Smyrna…"></label>\n'
            f'{typ}<label>Interest<select id="cat">{opts}</select></label>\n<label>Child’s age<select id="age">{ages}</select></label>\n{area}{season}'
            '<label>Sort<select id="sort"><option value="soon" selected>Sign-up date</option><option value="name">Name A–Z</option><option value="price">Lowest price</option></select></label>\n'
            '<div class="filter-actions"><label class="chk"><input id="low" type="checkbox"> Free / low-cost / aid only</label>'
            '<label class="chk"><input id="open" type="checkbox"> 2027 registration open</label>'
            '<label class="chk"><input id="care" type="checkbox"> Extended care / aftercare</label>'
            '<button type="button" id="reset" class="btn ghost sm">Reset</button></div></form>\n'
            '<div class="chips" role="group" aria-label="Popular interests">' + "".join(f'<button type="button" class="chip" data-cat="{k}">{e(l)}</button>' for k, l in chips) + '</div>\n')

def itemlist(name, items):
    return json.dumps({"@context": "https://schema.org", "@type": "ItemList", "name": name, "numberOfItems": len(items),
        "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": c["name"], "url": BASE + camp_url(c) if c.get("slug") else c["source_url"]} for i, c in enumerate(items)]}, ensure_ascii=False)

def sub_once(pat, repl, s, flags=re.S):
    n = re.subn(pat, lambda m: repl, s, count=1, flags=flags)
    assert n[1] == 1, pat[:60]
    return n[0]


def add_classes_nav(s, prefix):
    """Insert a Classes nav link after Camps if it is not already there."""
    if re.search(r'href="[^"]*classes/"[^>]*>Classes</a>', s):
        return s
    s2, n = re.subn(r'(<nav aria-label="Main"><a href="(?:\.\./)?#camps">Camps</a>)',
                    rf'\1<a href="{prefix}classes/">Classes</a>', s, count=1)
    return s2 if n else s

home_items = _offering.visible_items(C); cobb_items = [c for c in C if c["county"] in ("cobb", "metro") and not _offering.hide_from_browse(c)]
DEADLINE_SKIP = {"Cobb Library “The Basics” Storytime","Cobb Library Family Storytime (Vinings)","Cobb Library Prek Bilingual Storytime (Sibley)","Cobb Library Baby Storytime (Mountain View)","Salvation Army of Cobb Summer Day Camp","Salvation Army of Cobb After School Program","Cobb County School District After School Program (ASP)","Girls Inc. of Greater Atlanta Break Camp","Bricks 4 Kidz Marietta–Smyrna LEGO Robotics STEAM Camps","Snapology of Kennesaw STEM & Robotics Camps","Cobb PARKS Creative Art Camps","Cobb PARKS Performing Arts Camps (Jennie T. Anderson Theatre)","Cobb PARKS Tennis Camps","Cobb PARKS Unlimited Gymnastics Camp","Cobb PARKS Nature Camps (Green Meadows)","YMCA of Metro Atlanta Swim Lessons","Smyrna Parks & Recreation Youth Classes","Cobb Library LEGO Club (Sewell Mill)","Cobb Library LEGO Club (Powder Springs)","Sandy Springs Racquet Center Junior Tennis Summer Camp","AYTEF Community Summer Tennis Camp (Fair Oaks Tennis Center)","Camp Autrey Mill (nature, history & live animals)","Chastain Horse Park Horseback Basics Summer Camp","Camp Kingfisher Survival & Grow Specialty Camps","Camp Flix Filmmaking Camp (Emory)","Camp Flix Junior (animation filmmaking)","Atlanta Archery Club “Way of the Bow” Summer Camp","NOC Chattahoochee River Explorer Youth Day Camp (Roswell)","NOC Teen River Camps (Chattahoochee & Southeastern River Explorer)","Flour Power East Cobb Cooking Camps","Cherokee Outdoor YMCA Specialty Camps (Mountain Biking, Fishing, Water Sports)","Club SciKidz Special Effects & Filmmaking Camps","Central Rock Gym Climbing Day Camps (Kennesaw & Atlanta)","The Art Place at Mountain View Arts Classes","Mable House Arts Center Youth Classes","The Art Station – Big Shanty Youth & Teen Art Classes","Marietta Cobb Museum of Art Studio & Youth Classes","Vinings School of Art Children’s Classes (Smyrna)","Cobb PARKS Youth Tennis Lessons & Clinics","Cobb PARKS Recreation Center Youth & Homeschool Classes","School of Rock East Cobb Music Programs","Code Ninjas East Cobb Year-Round Coding Programs","Marietta Custer Park Youth Sports Classes & Leagues","Johnson Ferry Introductory Golf Camp","Johnson Ferry Dance Camps (Preschool & Elementary)","Johnson Ferry Rising Stars Basketball Camp","Johnson Ferry Flag Football Camp","Johnson Ferry Soccer Camp"}
deadlines = '<ul class="deadlines">' + "".join(f'<li><strong>{e(c["name"])}</strong><span>{e(c["registration"])}</span></li>' for c in C if c["name"] not in DEADLINE_SKIP and not _offering.hide_from_browse(c)) + '</ul>'
free = '<ul class="freelist">' + "".join(f'<li><a href="{e(c["source_url"])}" rel="noopener" target="_blank">{e(c["name"])}</a> <span class="small">{e(c["price_week"])}</span></li>' for c in C if (c["free_low_cost"] or c["price_low"] == 0) and not _offering.hide_from_browse(c)) + '</ul>'

LAB = dict(INTERESTS); LAB["free"] = "Free programs"
def card(c, show_county=True):
    tg = [k for k in c.get("interests", []) if k not in ("free", "unusual")][:4]
    price = "Price: see site" if c["price_low"] is None else ("Free" if c["price_low"] == 0 else f"From ${c['price_low']}")
    b = f'<span class="badge price">{e(price)}</span><span class="badge age">{e(ages_label(c))}</span>'
    if c.get("type") == "class": b += '<span class="badge kind">Class</span>'
    if c["free_low_cost"]: b += '<span class="badge ok">Free/low-cost/aid</span>'
    if "unusual" in c.get("interests", []): b += '<span class="badge odd">Unusual</span>'
    if _offering.show_no_dates_badge(c): b += f'<span class="badge nodates">{e(_offering.NO_DATES)}</span>'
    cn = f' · <strong>{e(COUNTY.get(c["county"], ""))}</strong>' if show_county and c["county"] in COUNTY else ""
    tags = ('<p class="tags">' + "".join(f'<span class="tag">{e(LAB.get(k, k))}</span>' for k in tg) + '</p>') if tg else ""
    flag = flag_html(c)
    dates = _offering.browse_dates_text(c)
    return (f'<article class="card" data-slug="{e(c.get("slug") or "")}"><div class="badges">{b}</div><h3><a href="{e(camp_url(c))}">{e(c["name"])}</a></h3><p class="meta">{e(c["category"])} · {e(c["area"])}{cn}</p>{tags}{flag}'
            f'<dl><dt>Price</dt><dd>{e(c["price_week"])}' + (f' <span class="small">{e(c["price_note"])}</span>' if c["price_note"] else "") +
            f'</dd><dt>Dates</dt><dd>{e(dates)}</dd><dt>Sign-up</dt><dd>{e(c["registration"])}</dd></dl>'
            f'<p class="src"><a href="{e(camp_url(c))}">Full details</a> · <a href="{e(c["source_url"])}" target="_blank" rel="noopener">Provider page ↗</a> <span class="small">checked {e(c["last_checked"])}</span></p>'
            f'<div class="card-actions"><button type="button" class="btn sm add-cal" data-slug="{e(c.get("slug") or "")}" data-camp="{e(c["name"])}">Add to your calendar</button>{_bl0.save_btn(c, "sm")}{_bl0.invite_link(c, "sm")}</div>{_bl0.dates_note()}</article>')
def static_grid(items, show_county=True):
    # Server-rendered copy of every listing so crawlers/AI and no-JS readers get full facts; app.js re-renders it with filters.
    # Default order matches app.js sort=soon (upcoming sign-up, then published 2027 sessions, then name).
    return '<div id="grid" class="grid">' + "".join(card(c, show_county) for c in sorted(items, key=directory_key)) + '</div>'
GRID_RE = r'<div id="grid" class="grid">.*?</div>(?=<div id="aff-slot">)'

# ---- "Next sign-up dates" strip (top of homepage): the next 5 announced reg_dates.
# Repetitive same-provider winter-class notices share one slot so camp sign-ups stay visible.
import datetime
TODAY = datetime.date.today().isoformat()

def directory_key(c):
    """Upcoming sign-up first, then camps with published 2027 sessions, then name."""
    regs = [r["date"] for r in (c.get("reg_dates") or []) if r.get("date") and r["date"] >= TODAY]
    if regs:
        return (0, min(regs), c["name"])
    sess = [s["start"] for s in (c.get("sessions") or []) if s.get("start")]
    if sess:
        return (1, min(sess), c["name"])
    return (2, "", c["name"])

def short_label(label):
    s = re.sub(r"\s+", " ", label or "").strip()
    if re.search(r"windows vary by class", s, re.I):
        return "Registration begins"
    s = re.sub(r"(?i)^2027 summer camp registration opens$", "Summer registration opens", s)
    if len(s) > 40:
        s = s[:37].rsplit(" ", 1)[0].rstrip(" ,;:—-") + "…"
    return s or "Sign-up date"

def provider_key(c):
    p = c.get("provider") or c["name"]
    if re.match(r"(?i)cobb (?:county )?parks\b", p):
        return "Cobb County PARKS"
    return p

def repetitive_class(c, label):
    l = (label or "").lower()
    if "windows vary by class" in l:
        return True
    return c.get("type") == "class" and "registration begins" in l and "winter" in l

def next_deadlines(n=5):
    rows = []
    for c in C:
        for r in c.get("reg_dates") or []:
            if r.get("date") and r["date"] >= TODAY:
                rows.append((r["date"], r.get("label") or "", c))
    rows.sort(key=lambda t: (t[0], t[2]["name"]))
    groups = {}
    for d, label, c in rows:
        if repetitive_class(c, label):
            groups.setdefault((d, provider_key(c), short_label(label)), []).append(c)
    out, seen, emitted = [], set(), set()
    for d, label, c in rows:
        if c["name"] in seen:
            continue
        if repetitive_class(c, label):
            key = (d, provider_key(c), short_label(label))
            if key in emitted:
                continue
            emitted.add(key)
            camps = []
            for camp in groups[key]:
                if camp["name"] not in seen:
                    seen.add(camp["name"])
                    camps.append(camp)
            if not camps:
                continue
            sl = short_label(label)
            if len(camps) == 1:
                out.append({"date": d, "label": sl, "title": camps[0]["name"], "href": camp_url(camps[0])})
            else:
                pk = provider_key(camps[0])
                who = "Cobb PARKS" if pk == "Cobb County PARKS" else pk
                out.append({"date": d, "label": sl, "title": f"{who} classes ({len(camps)} programs)", "href": "/classes/"})
        else:
            seen.add(c["name"])
            out.append({"date": d, "label": short_label(label), "title": c["name"], "href": camp_url(c)})
        if len(out) == n:
            break
    return out

def nd_strip():
    items = next_deadlines()
    if not items: return '<!--nextdl--><!--/nextdl-->'
    li = []
    for it in items:
        d = it["date"]
        dt = datetime.date.fromisoformat(d)
        li.append(
            f'<li data-date="{d}"><time datetime="{d}">{dt.strftime("%a %b ")}{dt.day}</time>'
            f'<a href="{e(it["href"])}">{e(it["title"])}</a><span>{e(it["label"])}</span></li>')
    return ('<!--nextdl--><section class="wrap nextdl" aria-labelledby="nd-h"><div class="nd-head"><h2 id="nd-h">Next sign-up dates</h2>'
            '<p class="nd-links"><a href="#alerts">Deadline alerts</a> · <a href="#deadlines">All deadlines</a></p></div><ol class="nd-list">' + "".join(li) + '</ol>'
            '<p class="small">Dates as published by each camp. We don’t hold spots; register with the camp.</p></section><!--/nextdl-->')

HOME_TITLE = "Summer Camps 2027 in Atlanta & Cobb County — Prices, Ages & Deadlines"
HOME_DESC = ("Compare 2027 summer camps in Atlanta and Cobb County (Marietta, East Cobb, Smyrna, Kennesaw, Acworth, Roswell): "
             "published prices, ages, session weeks and registration dates, each linked to the camp’s own page.")
HOME_H1 = "Summer camps 2027 across metro Atlanta"
HOME_LEDE = ("Real prices, ages and sign-up dates from each camp’s own site, "
             "so you can plan summer before the good weeks fill up.")
HOME_ART = (
    '<div class="art-frame"><svg class="art" viewBox="0 0 420 300" aria-hidden="true">'
    '<defs>'
    '<linearGradient id="akcSky" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#ffe6c2"/><stop offset="58%" stop-color="#fff6ea"/><stop offset="100%" stop-color="#f3e4cf"/></linearGradient>'
    '<linearGradient id="akcFar" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#a9d4be"/><stop offset="100%" stop-color="#7eb89f"/></linearGradient>'
    '<linearGradient id="akcMid" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#3d8d7e"/><stop offset="100%" stop-color="#2a7066"/></linearGradient>'
    '<linearGradient id="akcNear" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#1f5f5b"/><stop offset="100%" stop-color="#143e3b"/></linearGradient>'
    '</defs>'
    '<rect width="420" height="300" rx="22" fill="url(#akcSky)"/>'
    '<circle cx="318" cy="72" r="48" fill="#f2a541" opacity=".16"/>'
    '<circle cx="318" cy="72" r="28" fill="#f2a541"/>'
    '<circle cx="328" cy="64" r="8" fill="#ffe6bc" opacity=".75"/>'
    '<g fill="#fff" opacity=".9"><ellipse cx="86" cy="58" rx="28" ry="13"/><ellipse cx="108" cy="52" rx="18" ry="12"/><ellipse cx="66" cy="56" rx="16" ry="10"/></g>'
    '<path d="M0 168C72 138 118 160 176 132C238 102 278 148 348 118C386 100 408 112 420 106V300H0Z" fill="url(#akcFar)"/>'
    '<g fill="#24685f"><path d="M46 152 64 110 82 152Z"/><path d="M68 158 90 104 112 158Z"/><path d="M248 146 264 112 280 146Z"/></g>'
    '<path d="M0 200C86 166 136 214 208 176C276 140 324 188 420 158V300H0Z" fill="url(#akcMid)"/>'
    '<g><rect x="166" y="166" width="76" height="48" rx="2" fill="#f0c09a"/><path d="M154 170 204 132 254 170Z" fill="#c4553b"/>'
    '<rect x="196" y="186" width="16" height="28" rx="1" fill="#6b3f2a"/><rect x="176" y="178" width="14" height="12" rx="1" fill="#fff8ee"/>'
    '<rect x="220" y="178" width="14" height="12" rx="1" fill="#fff8ee"/><rect x="178" y="180" width="5" height="8" fill="#f2a541" opacity=".55"/></g>'
    '<g><path d="M104 198 126 142 148 198Z" fill="#174a46"/><path d="M116 188 136 142 156 188Z" fill="#1d5c54"/>'
    '<rect x="128" y="198" width="6" height="16" fill="#6b3f2a"/><path d="M302 190 320 144 338 190Z" fill="#174a46"/>'
    '<rect x="316" y="190" width="5" height="14" fill="#6b3f2a"/></g>'
    '<path d="M0 238C96 208 156 252 246 224C318 202 366 230 420 214V300H0Z" fill="url(#akcNear)"/>'
    '<path d="M204 214C216 230 232 226 248 244C262 258 284 252 304 266" fill="none" stroke="#f3d7a6" stroke-width="5" stroke-linecap="round"/>'
    '<g><circle cx="84" cy="250" r="3.5" fill="#e76f51"/><circle cx="96" cy="256" r="3" fill="#f2a541"/><circle cx="74" cy="258" r="2.5" fill="#fff"/>'
    '<circle cx="342" cy="248" r="3" fill="#f2a541"/><circle cx="354" cy="254" r="2.5" fill="#e76f51"/></g>'
    '</svg></div>'
)

def landing_page(slug):
    return next(p for p in _bl0.PAGES if p["slug"] == slug)

def landing_counts(slug):
    p = landing_page(slug)
    items = [c for c in C if p["filter"](c) and not _offering.hide_from_browse(c)]
    items2 = [c for c in C if p.get("second") and p["second"]["filter"](c) and not _offering.hide_from_browse(c)] if p.get("second") else []
    return items, items2

def count_label(n, extra=None):
    if extra:
        return f"{n} verified listings + {extra} low-cost/aid"
    return f"{n} verified listing" + ("" if n == 1 else "s")

def home_find_bar():
    ages = '<option value="">Any age</option><option value="0">Under 1</option>' + "".join(f'<option value="{i}">{i}</option>' for i in range(1, 19))
    area = '<option value="all">All areas</option>' + "".join(f'<option value="{k}">{e(v)}</option>' for k, v in COUNTY.items() if k != "metro")
    season = ('<option value="all">All seasons</option><option value="summer">Summer 2027</option>'
              '<option value="feb">February / Winter Break</option><option value="spring">Spring Break</option>'
              '<option value="year">Year-round / Classes</option>')
    return ('<form class="find-bar" id="find-bar" action="#camps" method="get">'
            '<p class="find-kicker">Find a camp</p>'
            f'<label>Child’s age<select id="find-age">{ages}</select></label>'
            f'<label>Week / season<select id="find-season">{season}</select></label>'
            f'<label>Area<select id="find-area">{area}</select></label>'
            '<button type="submit" class="btn">Show camps</button></form>')

def home_hero():
    return (
        '<!--hero--><section class="hero"><div class="wrap hero-in"><div>'
        '<p class="eyebrow">GREATER METRO ATLANTA · COBB, NORTH FULTON, IN-TOWN ATLANTA &amp; DECATUR</p>'
        f'<h1>{HOME_H1}</h1>'
        f'<p class="lede">{e(HOME_LEDE)}</p>'
        + home_find_bar() +
        '<div class="cta"><a class="btn" href="planner/">Plan summer 2027 →</a>'
        '<a class="btn ghost" href="#camps">Browse camps</a>'
        '<a class="btn ghost" href="classes/">Browse classes</a></div>'
        '<p class="small hero-note">Cobb, North Fulton, in-town Atlanta and Decatur. '
        'We don’t hold spots; register with the camp.</p>'
        '</div>' + HOME_ART + '</div></section><!--/hero-->'
    )

def dig_card(href, title, line, count=None, extra=""):
    cnt = f'<span class="dig-count">{e(count)}</span>' if count else ""
    more = f'<p class="dig-extra">{extra}</p>' if extra else ""
    return (f'<article class="dig-card"><a class="dig-main" href="{e(href)}"><strong>{e(title)}</strong>'
            f'<span class="dig-line">{e(line)}</span>{cnt}</a>{more}</article>')

def home_dig():
    feb, _ = landing_counts("february-break-camps-cobb")
    farm, _ = landing_counts("horse-farm-camps-atlanta")
    tennis, _ = landing_counts("tennis-camps-atlanta")
    free, free2 = landing_counts("free-kids-programs-cobb")
    swim_n = sum(1 for c in home_items if "swim" in (c.get("interests") or []))
    class_n = sum(1 for c in home_items if c.get("type") == "class")
    cards = [
        dig_card("planner/", "Summer 2027 planner",
                 "See which weeks you still need covered, then pick camps that fit."),
        dig_card("february-break-camps-cobb/", "School-break camps",
                 "February and winter-break weeks in Cobb, from each camp’s own page.",
                 count_label(len(feb))),
        dig_card("horse-farm-camps-atlanta/", "Farm, horse & offbeat",
                 "Barns, riding, animals, and the camps that don’t fit a usual list.",
                 count_label(len(farm)),
                 extra='<a href="?interest=unusual#camps" data-interest="unusual">Farm, horse &amp; offbeat camps</a><a href="unique-camps-atlanta/">Unique and offbeat camps</a>'),
        dig_card("tennis-camps-atlanta/", "Sports & tennis",
                 "Tennis camps, lessons, and clinics around Atlanta and Cobb.",
                 count_label(len(tennis)),
                 extra='<a href="?interest=tennis#camps" data-interest="tennis">Tennis</a>'),
        dig_card("?interest=swim#camps", "Swim lessons",
                 "Swim lessons and water programs from the full camp list.",
                 f"{swim_n} program" + ("" if swim_n == 1 else "s")),
        dig_card("free-kids-programs-cobb/", "Free & low-cost",
                 "Library programs, free clubs, and camps that list financial aid.",
                 count_label(len(free), len(free2) or None),
                 extra='<a href="#free">Free &amp; low-cost</a>'),
        dig_card("classes/", "Year-round classes",
                 "Year-round classes for the weeks that aren’t summer camp.",
                 f"{class_n} program" + ("" if class_n == 1 else "s")),
    ]
    return ('<!--dig--><section class="wrap dig-into" aria-labelledby="dig-h">'
            '<div class="sec-head"><h2 id="dig-h">Dig into camps</h2>'
            '<p>Start with the kind of week you need. Each list uses the same verified listings.</p></div>'
            '<div class="dig-grid">' + "".join(cards) + '</div></section><!--/dig-->')

def upsert_home_hero(s):
    block = home_hero()
    if "<!--hero-->" in s and "<!--/hero-->" in s:
        return re.sub(r"<!--hero-->.*?<!--/hero-->", lambda m: block, s, count=1, flags=re.S)
    return re.sub(r'<section class="hero">.*?</section>', lambda m: block, s, count=1, flags=re.S)

def upsert_home_dig(s):
    block = home_dig()
    if "<!--dig-->" in s and "<!--/dig-->" in s:
        return re.sub(r"<!--dig-->.*?<!--/dig-->", lambda m: block, s, count=1, flags=re.S)
    if "<!--/hero-->" in s:
        return s.replace("<!--/hero-->", "<!--/hero-->" + block, 1)
    return s.replace("<!--discover-->", block + "<!--discover-->", 1)

# ---- home
p = f"{R}/index.html"; s = open(p).read()
s = re.sub(r'<title>[^<]*</title>', f'<title>{e(HOME_TITLE)}</title>', s, count=1)
s = re.sub(r'(<meta name="description" content=")[^"]*(")', lambda m: m.group(1) + e(HOME_DESC) + m.group(2), s, count=1)
s = re.sub(r'(<meta property="og:title" content=")[^"]*(")', lambda m: m.group(1) + e(HOME_TITLE) + m.group(2), s, count=1)
s = re.sub(r'(<meta property="og:description" content=")[^"]*(")', lambda m: m.group(1) + e(HOME_DESC) + m.group(2), s, count=1)
s = upsert_home_hero(s)
s = upsert_home_dig(s)
s = s.replace('<h1>Find Atlanta kids’ camps by price, age &amp; deadline</h1>', f'<h1>{HOME_H1}</h1>')
s = s.replace('<h1>Atlanta &amp; Cobb summer camps 2027: compare price, age &amp; deadline</h1>', f'<h1>{HOME_H1}</h1>')
if "<!--nextdl-->" in s: s = re.sub(r"<!--nextdl-->.*?<!--/nextdl-->", lambda m: nd_strip(), s, flags=re.S)
else: s = s.replace('<section id="camps"', nd_strip() + '<section id="camps"', 1)
s = re.sub(r'<section class="wrap planner-promo"[\s\S]*?</section>', '', s, count=1)
s = sub_once(r'<form class="filters" id="filters".*?</div>\n(?=<div id="act-alert")', filters(True), s)
s = sub_once(r'<script type="application/ld\+json">\{"@context": "https://schema.org", "@type": "ItemList".*?</script>', '<script type="application/ld+json">' + itemlist("Atlanta kids' camps, classes and free programs", home_items) + '</script>', s)
s = sub_once(r'<ul class="deadlines">.*?</ul>', deadlines, s)
s = sub_once(GRID_RE, static_grid(home_items), s)
s = re.sub(r'<p id="count" aria-live="polite">[^<]*</p>', f'<p id="count" aria-live="polite">{len(home_items)} programs</p>', s)
s = sub_once(r'<ul class="freelist">.*?</ul>', free, s)
s = re.sub(r'\(latest check \d{4}-\d{2}-\d{2}\)', f'(latest check {V})', s)
if 'data-interest="unusual"' not in s:
    s = s.replace('<p class="small">Now covering <a href="cobb/">Cobb County</a> · more metro counties coming as we verify them.</p>',
                  '<p class="small">Cobb County first, plus North Fulton and Atlanta/DeKalb · <a href="?interest=unusual#camps" data-interest="unusual">Farm, horse &amp; offbeat camps</a> · <a href="?interest=tennis#camps" data-interest="tennis">Tennis</a> · <a href="?interest=swim#camps" data-interest="swim">Swim lessons</a></p>')
open(p, "w").write(s)
dialog = re.search(r'<dialog id="alert-dlg".*?</dialog>', s, re.S).group(0)

# ---- classes
class_items = [c for c in C if c.get("type") == "class" and not _offering.hide_from_browse(c)]
p = f"{R}/classes/index.html"
if os.path.exists(p):
    s = open(p).read()
    s = sub_once(r'<form class="filters" id="filters".*?</div>\n(?=<div id="act-alert")', filters(True, page="classes"), s)
    s = sub_once(r'<script type="application/ld\+json">\{"@context": "https://schema.org".*?</script>', '<script type="application/ld+json">' + itemlist("Atlanta-area kids' classes and year-round programs", class_items) + '</script>', s)
    s = sub_once(GRID_RE, static_grid(class_items), s)
    s = re.sub(r'<p id="count" aria-live="polite">[^<]*</p>', f'<p id="count" aria-live="polite">{len(class_items)} programs</p>', s)
    s = re.sub(r'— \d+ (?:classes|programs), each linked to its source\.', f'— {len(class_items)} classes, each linked to its source.', s)
    VL = max(c["last_checked"] for c in class_items)
    s = re.sub(r'\(latest check \d{4}-\d{2}-\d{2}\)', f'(latest check {VL})', s)
    s = sub_once(r'<dialog id="alert-dlg".*?</dialog>', dialog.replace('href="privacy/', 'href="../privacy/'), s)
    open(p, "w").write(s)


# ---- cobb
p = f"{R}/cobb/index.html"; s = open(p).read()
s = sub_once(r'<form class="filters" id="filters".*?</div>\n(?=<div id="act-alert")', filters(False), s)
s = sub_once(r'<script type="application/ld\+json">\{"@context": "https://schema.org".*?</script>', '<script type="application/ld+json">' + itemlist("Cobb County kids' camps, classes and free programs", cobb_items) + '</script>', s)
s = sub_once(GRID_RE, static_grid(cobb_items, False), s)
s = re.sub(r'<p id="count" aria-live="polite">[^<]*</p>', f'<p id="count" aria-live="polite">{len(cobb_items)} programs</p>', s)
s = re.sub(r'— \d+ programs, each linked to its source\.', f'— {len(cobb_items)} programs, each linked to its source.', s)
VC = max(c["last_checked"] for c in cobb_items)
s = re.sub(r'\(latest check \d{4}-\d{2}-\d{2}\)', f'(latest check {VC})', s)
s = sub_once(r'<dialog id="alert-dlg".*?</dialog>', dialog.replace('href="privacy/', 'href="../privacy/'), s)
open(p, "w").write(s)

p = f"{R}/planner/index.html"
if os.path.exists(p):
    s = open(p).read(); s = sub_once(r'<dialog id="alert-dlg".*?</dialog>', dialog.replace('href="privacy/', 'href="../privacy/'), s); open(p, "w").write(s)

for f in ["featured/index.html", "privacy/index.html", "planner/index.html", "preferences/index.html"]:
    p = f"{R}/{f}"
    if not os.path.exists(p): continue
    s = open(p).read(); s = re.sub(r'\(latest check \d{4}-\d{2}-\d{2}\)', f'(latest check {V})', s); open(p, "w").write(s)

p = f"{R}/llms.txt"; s = open(p).read()
s = re.sub(r'Last verified listings: .*', f'Last verified listings: {V}', s)
s = re.sub(r'Listing count: .*', f'Listing count: {len(C)} programs (' + str(sum(1 for c in C if c.get("type","camp")!="class")) + ' camps, ' + str(sum(1 for c in C if c.get("type")=="class")) + ' classes; incl. outdoor & adventure, swim lessons, tennis, farm/nature, filmmaking, cooking and free library programs)', s)
s = re.sub(r'Coverage today: .*', 'Coverage today: Cobb County first (Marietta, East Cobb, Smyrna, Kennesaw, Acworth, Powder Springs), plus North Fulton and Atlanta/DeKalb programs that publish public pages, and a few north Georgia overnight / day-trip outdoor camps.', s)
s = s.replace('filters by type, age, price;', 'filters by interest (tennis, farm & animals, horses, nature, art, swim, dance, STEM, free…), child’s age, area, season/break, 2027 registration, extended care and price; shareable filter URLs like /?interest=farm&age=8&area=cobb;')
s = s.replace('filters by type (camp or class), interest (outdoor & adventure, ninja & parkour, tennis, farm & animals, horses, nature, survival skills, unusual & offbeat, art, theatre/film, music, swim, dance, STEM, free…), child’s age, area and price; shareable filter URLs like /?interest=farm&age=8&area=cobb&type=class (parameters: interest=<tag>, type=camp|class, age=0–18, area=cobb|north-fulton|atlanta|day-trip, q=<text>, free=1, sort=price);',
              'filters by type (camp or class), interest (outdoor & adventure, ninja & parkour, tennis, farm & animals, horses, nature, survival skills, unusual & offbeat, art, theatre/film, music, swim, dance, STEM, free…), child’s age, area, season/break, 2027 registration open, extended care and price; shareable filter URLs like /?interest=farm&age=8&area=cobb&type=class (parameters: interest=<tag>, type=camp|class, age=0–18, area=cobb|north-fulton|atlanta|day-trip, q=<text>, free=1, open=1, care=1, season=summer|feb|spring|year, sort=price);')
# Do not advertise raw bulk JSON dumps in the AI front door.
s = re.sub(r'(?m)^- \[Machine-readable listings\]\(https://atlantakidscamps.com/data\.json\):.*\n', '', s)
s = s.replace(' Machine-readable: https://atlantakidscamps.com/events.json', '')
s = s.replace(' Machine-readable: https://atlantakidscamps.com/parties.json', '')
open(p, "w").write(s)
p = f"{R}/sitemap.xml"; s = open(p).read()
if "/planner/" not in s: s = s.replace(f"<url><loc>{BASE}/cobb/</loc>", f"<url><loc>{BASE}/planner/</loc><lastmod>{V}</lastmod></url><url><loc>{BASE}/cobb/</loc>")
if "/classes/" not in s: s = s.replace(f"<url><loc>{BASE}/cobb/</loc>", f"<url><loc>{BASE}/classes/</loc><lastmod>{V}</lastmod></url><url><loc>{BASE}/cobb/</loc>")
s = re.sub(r'<lastmod>[^<]+</lastmod>', f'<lastmod>{V}</lastmod>', s); open(p, "w").write(s)
print("synced", len(C), "camps;", len(cobb_items), "on Cobb page")


# ---- Classes nav link (home + subpages)
p = f"{R}/index.html"; s = open(p).read(); open(p, "w").write(add_classes_nav(s, ""))
for f in ["cobb/index.html", "classes/index.html", "featured/index.html", "privacy/index.html", "planner/index.html", "preferences/index.html", "account/index.html"]:
    p = f"{R}/{f}"
    if os.path.exists(p):
        s = open(p).read(); open(p, "w").write(add_classes_nav(s, "../"))

# ---- every static page: real PNG share image (Facebook/iMessage don't render SVG)
OG = ('<meta property="og:image" content="https://atlantakidscamps.com/og.png"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">'
      '<meta property="og:image:alt" content="Atlanta Kids Camps: summer camps 2027 in Atlanta and Cobb"><meta name="twitter:card" content="summary_large_image">')
for root, dirs, files in os.walk(R):
    dirs[:] = [d for d in dirs if not d.startswith(".") and d not in ("tools", "shots", "camps")]
    for f in files:
        if not f.endswith(".html"): continue
        p = os.path.join(root, f); s0 = open(p).read(); s1 = s0
        s1 = re.sub(r'<meta property="og:image" content="[^"]*og\.svg">(?:<meta property="og:image:[a-z]+" content="[^"]*">)*(?:<meta name="twitter:card" content="summary(?:_large_image)?">)?', lambda m: OG, s1)
        if s1 != s0: open(p, "w").write(s1)

# ---- search-matching landing pages (+ sitemap, llms.txt, homepage "Popular searches")
_bl = _load("build_landing")
print("landing pages:"); _bl.build()

# ---- per-camp pages (/camps/<slug>/) and town pages (+ sitemap, llms.txt)
_bp = _load("build_pages")
_bp.build()

# ---- parties and events directories (verified JSON only)
_bd = _load("build_directories")
print("events and parties:")
_bd.build()

def apply_nav(s):
    """Rewrite the main nav in place so hand-maintained pages pick up the shared menu."""
    m = re.search(r'<nav aria-label="Main".*?</nav>', s, re.S)
    if not m:
        return s
    block = m.group(0)
    hm = re.search(r'href="([^"]*)#camps"', block)
    if not hm:
        return s
    current = None
    cm = re.search(r'href="([^"]+)"[^>]*aria-current="page"|aria-current="page"[^>]*href="([^"]+)"', block)
    if cm:
        href = cm.group(1) or cm.group(2)
        for key, bit in (("account", "account/"), ("planner", "planner/"), ("events", "events/"),
                         ("parties", "parties/"), ("classes", "classes/"),
                         ("cobb", "cobb/"), ("featured", "featured/"), ("camps", "#camps")):
            if bit in href:
                current = key
                break
    return s[:m.start()] + _bl.nav_html(hm.group(1), current) + s[m.end():]

for root, dirs, files in os.walk(R):
    dirs[:] = [d for d in dirs if not d.startswith(".") and d not in ("tools", "shots")]
    for f in files:
        if not f.endswith(".html"):
            continue
        p = os.path.join(root, f)
        s0 = open(p).read()
        s1 = apply_nav(s0)
        if s1 != s0:
            open(p, "w").write(s1)

# ---- crawler rules + AI front door (keep nightly runs from advertising bulk dumps)
ROBOTS_TXT = """# Atlanta Kids Camps — search engines and live AI research/citation assistants welcome.
# Bulk scrapers and AI model-training crawlers: do not harvest the full database.
# Raw JSON dumps are for the site UI, not for indexing or dataset mirroring.

User-agent: Googlebot
User-agent: Bingbot
User-agent: Applebot
User-agent: DuckDuckBot
User-agent: OAI-SearchBot
User-agent: ChatGPT-User
User-agent: Claude-SearchBot
User-agent: Claude-User
User-agent: PerplexityBot
User-agent: Perplexity-User
User-agent: GrokBot
User-agent: xAI-Bot
Allow: /
Disallow: /data.json
Disallow: /events.json
Disallow: /parties.json
Disallow: /camps.embedded.js
Disallow: /api/
Disallow: /preferences/
Disallow: /account/
Disallow: /calendar/
Disallow: /invite/
Disallow: /i/

User-agent: GPTBot
User-agent: ClaudeBot
User-agent: Google-Extended
User-agent: Applebot-Extended
User-agent: CCBot
User-agent: Bytespider
User-agent: Meta-ExternalAgent
User-agent: Amazonbot
User-agent: Diffbot
User-agent: Scrapy
User-agent: anthropic-ai
Disallow: /

User-agent: *
Allow: /
Disallow: /data.json
Disallow: /events.json
Disallow: /parties.json
Disallow: /camps.embedded.js
Disallow: /api/
Disallow: /preferences/
Disallow: /account/
Disallow: /calendar/
Disallow: /invite/
Disallow: /i/

Sitemap: https://atlantakidscamps.com/sitemap.xml
"""
open(f"{R}/robots.txt", "w").write(ROBOTS_TXT)
p = f"{R}/llms.txt"; s = open(p).read()
s = re.sub(r'(?m)^- \[Machine-readable listings\]\(https://atlantakidscamps.com/data\.json\):.*\n', '', s)
s = s.replace(' Machine-readable: https://atlantakidscamps.com/events.json', '')
s = s.replace(' Machine-readable: https://atlantakidscamps.com/parties.json', '')
if "Welcome for live search and parent research; bulk scraping or dataset mirroring is not permitted." not in s:
    s = s.replace("Listing count:", "Welcome for live search and parent research; bulk scraping or dataset mirroring is not permitted.\n\nListing count:", 1)
open(p, "w").write(s)

# ---- AI-friendly hub tables, FAQs, Markdown guides (after landing/town pages exist)
_ai = _load("ai_hubs")
_ai.build()
