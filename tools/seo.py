#!/usr/bin/env python3
"""Search-engine files for berkeleytalks.com, generated from talks.json.

Run it on the website folder (the repo clone) after talks.json is updated:

    python3 -I tools/seo.py <site-dir>

It writes, inside <site-dir>:
  talk/<id>/index.html  one page per talk (title, when, where, speaker, host, picture,
                        a link to the event's own page) with schema.org Event data,
                        built from src/talk.html. Old talk/ pages are removed.
  sitemap.xml           the home page and every talk page
  robots.txt            allows everything and points to the sitemap
  404.html              Netlify's not-found page: a talk page that's gone (the talk has
                        passed or changed) sends the visitor to the home page instead
  index.html            refreshes the <noscript> list of talk links inside #list
                        (between the SEO:LIST markers), for crawlers without scripts

Needs only the Python standard library. site.css (the page's compiled CSS) comes
from tools/build.sh and doesn't change at refresh time.
"""
import datetime as dt
import html
import json
import os
import re
import shutil
import sys
from zoneinfo import ZoneInfo

ORIGIN = "https://berkeleytalks.com"
PT = ZoneInfo("America/Los_Angeles")


NOT_FOUND = """<!doctype html>
<html lang="en">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex">
<title>Page not found · Berkeley Talks</title>
<link rel="icon" type="image/png" href="/favicon.png">
<link rel="stylesheet" href="/site.css">
<script>
  // An old talk link (/talk/<id>/) opens that talk on the home page if it's still listed.
  var m = /^\\/talk\\/([0-9a-f]+)\\/?$/.exec(location.pathname);
  location.replace("/" + (m ? "#t-" + m[1] : ""));
</script>
<main class="gutter mx-auto max-w-xl py-16">
  <h1 class="font-heading text-3xl tracking-tight">That page isn't here</h1>
  <p class="mt-3 text-muted-foreground">The talk may have passed. <a class="font-medium text-foreground underline underline-offset-4" href="/">See every upcoming talk at Berkeley</a>.</p>
</main>
</html>
"""


def esc(s):
    return html.escape(str(s or ""), quote=True)


def https(u):
    return isinstance(u, str) and re.match(r"^https://[a-z0-9.-]+(?::443)?(?:/[^\s\"'<>\\]*)?$", u, re.I) and not re.search(r"(^|\.)google\.", u.split("/")[2], re.I)


def image_url(t):
    v = t.get("image")
    if https(v):
        return v
    if isinstance(v, str) and re.match(r"^img/[\w./-]+$", v) and ".." not in v:
        return ORIGIN + "/" + v
    return None


def when_parts(t):
    """(start datetime or date, end, human text) in Pacific time."""
    d = dt.date.fromisoformat(t["date"])
    end = dt.date.fromisoformat(t["end_date"]) if t.get("end_date") else None
    tm = t.get("time")
    start = d
    if tm and re.match(r"^\d{1,2}:\d{2}$", tm):
        h, m = map(int, tm.split(":"))
        start = dt.datetime(d.year, d.month, d.day, h, m, tzinfo=PT)
    day = f"{d:%A}, {d:%B} {d.day}, {d.year}"
    if end and end != d:
        txt = (f"{d:%B} {d.day} to {end:%B} {end.day}, {end.year}" if (d.year == end.year) else f"{d:%B} {d.day}, {d.year} to {end:%B} {end.day}, {end.year}")
        if isinstance(start, dt.datetime):
            txt += ", from " + clock(start)
    elif isinstance(start, dt.datetime):
        txt = f"{day}, {clock(start)}"
    else:
        txt = day
    return start, end, txt + (" (Pacific)" if isinstance(start, dt.datetime) else "")


def clock(x):
    return f"{x.hour % 12 or 12}:{x.minute:02d} {'AM' if x.hour < 12 else 'PM'}"


def online_only(t):
    loc = (t.get("location") or "").strip()
    return not loc or bool(re.match(r"^(online|zoom|virtual|webinar)\b", loc, re.I))


def describe(t, when_txt):
    bits = [when_txt + "."]
    if t.get("speaker"):
        bits.append(f"Speaker: {t['speaker']}.")
    if t.get("location"):
        bits.append(f"Where: {t['location']}.")
    if t.get("host"):
        bits.append(f"Hosted by {t['host']}.")
    s = " ".join(bits).replace("..", ".")
    return s if len(s) <= 300 else s[:297].rsplit(" ", 1)[0] + "…"


def event_ld(t, url, start, end, desc, img):
    """schema.org Event, only where Google's event guidelines allow it: a real talk at a
    physical place, open to the public (no application or approval), with confirmed details."""
    if t.get("type") == "deadline" or t.get("unconfirmed") or online_only(t):
        return None
    if t.get("registration") in ("approval", "application"):
        return None
    ev = {
        "@context": "https://schema.org",
        "@type": "Event",
        "name": t["title"],
        "startDate": start.isoformat(),
        "eventStatus": "https://schema.org/EventScheduled",
        "eventAttendanceMode": "https://schema.org/" + ("MixedEventAttendanceMode" if t.get("online") else "OfflineEventAttendanceMode"),
        "location": {
            "@type": "Place",
            "name": t["location"],
            "address": {"@type": "PostalAddress", "addressLocality": "Berkeley", "addressRegion": "CA", "addressCountry": "US"},
        },
        "description": desc,
        "url": url,
    }
    if end and end != (start.date() if isinstance(start, dt.datetime) else start):
        ev["endDate"] = end.isoformat()
    if img:
        ev["image"] = [img]
    if t.get("host"):
        ev["organizer"] = {"@type": "Organization", "name": t["host"]}
    return ev


def ld_script(obj):
    s = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
    return '<script type="application/ld+json">' + s.replace("</", "<\\/") + "</script>"


def page(tpl, t, today):
    url = f"{ORIGIN}/talk/{t['id']}/"
    start, end, when_txt = when_parts(t)
    desc = describe(t, when_txt)
    img = image_url(t)
    kind = t.get("image_kind") or "event"
    figure = ""
    if img:
        alt = (t.get("speaker") or "Speaker") if kind == "speaker" else ("Picture for " + t["title"])
        if kind == "event":
            # The event's own picture (often a flyer) shows whole at its own shape: a wide one
            # fills the width, a tall one is capped in height over a blurred copy of itself.
            figure = ('<figure class="relative overflow-hidden rounded-xl border bg-muted">'
                      f'<img src="{esc(img)}" alt="" aria-hidden="true" loading="lazy" referrerpolicy="no-referrer" class="absolute inset-0 size-full scale-125 object-cover opacity-70 blur-lg">'
                      f'<img src="{esc(img)}" alt="{esc(alt)}" referrerpolicy="no-referrer" class="relative mx-auto block max-h-[28rem] w-auto max-w-full"></figure>')
        else:
            # A photo of a person or place fills the frame, weighted to the top so heads stay in.
            figure = ('<figure class="relative h-56 overflow-hidden rounded-xl border bg-muted sm:h-80">'
                      f'<img src="{esc(img)}" alt="{esc(alt)}" referrerpolicy="no-referrer" class="absolute inset-0 size-full object-cover object-[50%_25%]"></figure>')
    rows = [("When", when_txt), ("Speaker", t.get("speaker")), ("Where", t.get("location")), ("Host", t.get("host"))]
    if t.get("registration") in ("required", "approval", "application", "paid"):
        rows.append(("Sign-up", {"required": "Registration required", "approval": "Registration with approval",
                                 "application": "By application", "paid": "Paid registration"}[t["registration"]]))
    details = "\n        ".join(
        f'<dt class="font-medium text-muted-foreground">{k}</dt><dd class="-mt-2 min-w-0 sm:mt-0">{esc(v)}</dd>'
        for k, v in rows if v)
    actions = []
    if https(t.get("url")):
        label = "Host's events" if t.get("url_kind") == "host" else "Event page"
        actions.append(f'<a class="btn-outline" href="{esc(t["url"])}" rel="noopener">{label}</a>')
    actions.append(f'<a class="btn-outline" href="/#t-{esc(t["id"])}">Add to calendar</a>')
    kicker = " · ".join(x for x in [t.get("area"), (t.get("type") or "").capitalize() if t.get("type") not in (None, "talk") else None, "Online too" if t.get("online") and not online_only(t) else ("Online" if t.get("online") else None)] if x)
    ld = event_ld(t, url, start, end, desc, img)
    crumbs = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "Berkeley Talks", "item": ORIGIN + "/"},
        {"@type": "ListItem", "position": 2, "name": t["title"], "item": url}]}
    fill = {
        "title": esc(t["title"]),
        "description": esc(desc),
        "canonical": esc(url),
        "og_image": esc(img or ORIGIN + "/og-2.png"),
        "twitter_card": "summary_large_image",
        "jsonld": "\n".join(ld_script(x) for x in (ld, crumbs) if x),
        "figure": figure,
        "kicker": esc(kicker),
        "details": details,
        "actions": "\n        ".join(actions),
    }
    out = tpl
    for k, v in fill.items():
        out = out.replace("{{" + k + "}}", v)
    out = re.sub(r"\n<!-- Classes used only in tools/seo\.py's snippets.*?-->", "", out, flags=re.S)
    assert "{{" not in out, "unfilled slot in talk page"
    return out, bool(ld)


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    site = os.path.abspath(sys.argv[1])
    data = json.load(open(os.path.join(site, "talks.json"), encoding="utf-8"))
    talks = [t for t in data["talks"] if re.fullmatch(r"[0-9a-f]{6,40}", str(t.get("id", "")))]
    tpl = open(os.path.join(site, "src", "talk.html"), encoding="utf-8").read()
    today = dt.datetime.now(PT).date()
    gen = str(data.get("generated") or today)[:10]
    # Keep today's and later talks (multi-day ones until they end).
    keep = [t for t in talks if dt.date.fromisoformat(t.get("end_date") or t["date"]) >= today]

    tdir = os.path.join(site, "talk")
    if os.path.isdir(tdir):
        shutil.rmtree(tdir)
    marked = 0
    for t in keep:
        d = os.path.join(tdir, t["id"])
        os.makedirs(d, exist_ok=True)
        doc, has_ld = page(tpl, t, today)
        marked += has_ld
        with open(os.path.join(d, "index.html"), "w", encoding="utf-8") as f:
            f.write(doc)

    urls = [(ORIGIN + "/", gen)] + [(f"{ORIGIN}/talk/{t['id']}/", gen) for t in keep]
    with open(os.path.join(site, "sitemap.xml"), "w", encoding="utf-8") as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n')
        for u, m in urls:
            f.write(f"  <url><loc>{esc(u)}</loc><lastmod>{m}</lastmod></url>\n")
        f.write("</urlset>\n")
    with open(os.path.join(site, "robots.txt"), "w", encoding="utf-8") as f:
        f.write(f"User-agent: *\nAllow: /\n\nSitemap: {ORIGIN}/sitemap.xml\n")

    with open(os.path.join(site, "404.html"), "w", encoding="utf-8") as f:
        f.write(NOT_FOUND)

    # The home page's list is drawn by script; this plain list of links sits inside it
    # for crawlers and browsers without scripts, and the script replaces it.
    ip = os.path.join(site, "index.html")
    idx = open(ip, encoding="utf-8").read()
    links = "".join(f'<li><a href="/talk/{t["id"]}/">{esc(t["title"])}</a> ({esc(when_parts(t)[2])})</li>' for t in keep)
    block = f'<!--SEO:LIST--><noscript><h2>Upcoming talks</h2><ul>{links}</ul></noscript><!--/SEO:LIST-->'
    new, n = re.subn(r"<!--SEO:LIST-->.*?<!--/SEO:LIST-->", lambda m: block, idx, flags=re.S)
    assert n == 1, "SEO:LIST markers missing from index.html"
    with open(ip, "w", encoding="utf-8") as f:
        f.write(new)
    print(f"seo: {len(keep)} talk pages ({marked} with Event data), sitemap {len(urls)} urls, index list refreshed")


if __name__ == "__main__":
    main()
