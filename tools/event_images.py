#!/usr/bin/env python3
"""Give each talk in talks.json the event's own picture (its flyer or page image).

The pictures are not downloaded: talks.json stores each image's https address and the
visitor's browser loads it. When a talk has no usable picture, the page draws a cover.

Files:
  links.json   {talk id: event page url}, written by md_to_json.py --links
  cache.json   what is already known, so a refresh only looks up new pages:
               {"page:<url>": {"image": url|null, "kind": "specific"|"default"|null, "checked": date},
                "id:<talk id>": {"page": url|null, "image": ..., "kind": ..., "checked": date}}
               ("id:" entries are for talks whose doc row has no link, found by search)
               "alt:<talk id>": {"image", "kind": "speaker"|"host"|"venue"|"topic"|null, "source", "checked"}
               (a related picture for a talk whose event has none of its own)
               "hostpage:<host>": {"page": url, "checked"}  (the host's own events page)
  merge sets "image_kind" ("event", or the related kind; the page crops "speaker" photos
  toward the face) and each talk's "url" (its "Event page" button): the doc's link, else the event
  page found by search ("id:" entry), else the host's events page (and "url_kind": "host").
  A talk with none gets no button. Never a search-engine link.

Commands:
  todo  talks.json links.json cache.json out_todo.json
        Writes the lookups still to do: {"pages": [url, ...], "events": [{id,title,date,host,where}, ...]}
  todo-alt talks.json links.json cache.json out_todo.json
        After merge: writes the talks that still have no picture and no "alt:" entry yet,
        as [{id,title,speaker,host,where,date,area,type,page}, ...], for a related-picture lookup.
  merge talks.json links.json cache.json [results.json ...]
        Adds lookup results to the cache, then sets "image" on every talk from it and
        rewrites talks.json. A results file is a JSON array of
        {"url": page, "image", "kind"} (for pages), {"id", "page", "image", "kind"} (for events),
        or {"id", "image", "kind": speaker|host|venue|topic|null, "source"} (related pictures),
        or {"id", "title", "speaker", "source"} (full text for a title or speaker the doc
        shortened with "…"; used only when it begins with the shortened text, or when
        "replaces": true because the event page now gives a different title),
        or {"id", "page", "host_page"} (event pages found for talks with no link; host_page is
        the host's events page, used when page is null).
        A talk's own event picture always wins; a related picture is used only when there is none.
"""
import datetime as dt
import json
import re
import sys
from collections import defaultdict

IMG_RE = re.compile(r"^https://[a-z0-9.-]+(?::443)?/[^\s\"'<>\\]*$", re.I)
DEBRIS_RE = re.compile(r"%3c|%3e|%22|</|/>", re.I)
ALT_KINDS = {"speaker", "host", "venue", "topic"}
DEFAULT_RE = re.compile(r"(^|[/_-])(default|placeholder|site[-_]?logo|og[-_]?default|share[-_]?default)([._/-]|$)", re.I)


def load(path, empty):
    try:
        return json.load(open(path, encoding="utf-8"))
    except FileNotFoundError:
        return empty


def usable(url):
    return isinstance(url, str) and len(url) <= 800 and IMG_RE.match(url) and not DEBRIS_RE.search(url)


def todo(talks_p, links_p, cache_p, out_p):
    talks = load(talks_p, {})["talks"]
    links, cache = load(links_p, {}), load(cache_p, {})
    pages = sorted({u for u in links.values() if "page:" + u not in cache})
    events = [{k: t.get(k2) for k, k2 in (("id", "id"), ("title", "title"), ("date", "date"), ("host", "host"), ("where", "location"))}
              for t in talks if t["id"] not in links and "id:" + t["id"] not in cache]
    json.dump({"pages": pages, "events": events}, open(out_p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"to look up: {len(pages)} event pages, {len(events)} events without a link")


def merge(talks_p, links_p, cache_p, results):
    data = load(talks_p, {})
    links, cache = load(links_p, {}), load(cache_p, {})
    today = dt.date.today().isoformat()
    for rp in results:
        for r in load(rp, []):
            entry = {"image": r.get("image"), "kind": r.get("kind"), "checked": today}
            if r.get("id") and "title" in r and "image" not in r:
                cache["full:" + r["id"]] = {"title": r.get("title"), "speaker": r.get("speaker"),
                                            "replaces": bool(r.get("replaces")), "checked": today}
                continue
            if r.get("id") and "host_page" in r:
                old = cache.get("id:" + r["id"], {})
                cache["id:" + r["id"]] = {**old, "page": r.get("page") or old.get("page"), "checked": today}
                t = next((t for t in data["talks"] if t["id"] == r["id"]), None)
                if t and r.get("host_page"):
                    cache["hostpage:" + t["host"]] = {"page": r["host_page"], "checked": today}
                continue
            if r.get("id") and (r.get("kind") in ALT_KINDS or ("source" in r and "page" not in r)):
                cache["alt:" + r["id"]] = {"image": r.get("image"), "kind": r.get("kind"), "source": r.get("source"), "checked": today}
            elif r.get("url"):
                cache["page:" + r["url"]] = entry
            elif r.get("id"):
                entry["page"] = r.get("page")
                cache["id:" + r["id"]] = entry
    json.dump(cache, open(cache_p, "w", encoding="utf-8"), ensure_ascii=False, indent=1, sort_keys=True)

    chosen = {}
    for t in data["talks"]:
        e = cache.get("page:" + links[t["id"]]) if t["id"] in links else cache.get("id:" + t["id"])
        img = e and e.get("image")
        if e and e.get("kind") == "specific" and usable(img) and not DEFAULT_RE.search(img.split("?")[0]):
            chosen[t["id"]] = img
    # A picture shared by three or more different talks is a site or department default, not a flyer.
    users = defaultdict(set)
    for t in data["talks"]:
        if t["id"] in chosen:
            users[chosen[t["id"]]].add(t["title"])
    shared = {u for u, titles in users.items() if len(titles) >= 3}
    n = n_alt = 0
    for t in data["talks"]:
        img = chosen.get(t["id"])
        alt = cache.get("alt:" + t["id"]) or {}
        t.pop("image_kind", None)
        if img and img not in shared:
            t["image"], t["image_kind"] = img, "event"
            n += 1
        elif alt.get("kind") in ALT_KINDS and usable(alt.get("image")):
            t["image"], t["image_kind"] = alt["image"], alt["kind"]
            n_alt += 1
        else:
            t.pop("image", None)
    # Titles and speakers that the doc shortened with "…": use the event page's full text.
    for t in data["talks"]:
        full = cache.get("full:" + t["id"]) or {}
        for k in ("title", "speaker"):
            v, short = full.get(k), (t.get(k) or "")
            if short.endswith("…") and isinstance(v, str) and len(v) <= 400 and "<" not in v \
                    and (full.get("replaces") or v.startswith(short[:-1].rstrip()[:40])):
                t[k] = v.strip()
    n_url = n_host = 0
    for t in data["talks"]:
        t.pop("url_kind", None)
        page = links.get(t["id"]) or (cache.get("id:" + t["id"]) or {}).get("page")
        hp = (cache.get("hostpage:" + t["host"]) or {}).get("page")
        if usable(page) and "google." not in page:
            t["url"] = page
            n_url += 1
        elif usable(hp) and "google." not in hp:
            t["url"], t["url_kind"] = hp, "host"
            n_host += 1
        else:
            t.pop("url", None)
    json.dump(data, open(talks_p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"{n_url} talks link to their event page, {n_host} to the host's events page")
    print(f"{n} of {len(data['talks'])} talks have their event's own picture, {n_alt} a related one"
          + (f"; dropped {len(shared)} shared default image(s)" if shared else ""))


def todo_alt(talks_p, links_p, cache_p, out_p):
    talks = load(talks_p, {})["talks"]
    links, cache = load(links_p, {}), load(cache_p, {})
    rows = [{"id": t["id"], "title": t.get("title"), "speaker": t.get("speaker"), "host": t.get("host"),
             "where": t.get("location"), "date": t.get("date"), "area": t.get("area"), "type": t.get("type"),
             "page": links.get(t["id"])}
            for t in talks if not t.get("image") and "alt:" + t["id"] not in cache]
    json.dump(rows, open(out_p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"to look up: {len(rows)} talks without a picture")


if __name__ == "__main__":
    cmd, args = sys.argv[1], sys.argv[2:]
    if cmd == "todo":
        todo(*args)
    elif cmd == "todo-alt":
        todo_alt(*args)
    elif cmd == "merge":
        merge(args[0], args[1], args[2], args[3:])
    else:
        sys.exit(__doc__)
