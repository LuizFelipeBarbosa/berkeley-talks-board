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

Commands:
  todo  talks.json links.json cache.json out_todo.json
        Writes the lookups still to do: {"pages": [url, ...], "events": [{id,title,date,host,where}, ...]}
  merge talks.json links.json cache.json [results.json ...]
        Adds lookup results to the cache, then sets "image" on every talk from it and
        rewrites talks.json. A results file is a JSON array of
        {"url": page, "image", "kind"} (for pages) or {"id", "page", "image", "kind"} (for events).
"""
import datetime as dt
import json
import re
import sys
from collections import defaultdict

IMG_RE = re.compile(r"^https://[a-z0-9.-]+(?::443)?/[^\s\"'<>\\]*$", re.I)
DEBRIS_RE = re.compile(r"%3c|%3e|%22|</|/>", re.I)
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
            if r.get("url"):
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
    n = 0
    for t in data["talks"]:
        img = chosen.get(t["id"])
        if img and img not in shared:
            t["image"] = img
            n += 1
        else:
            t.pop("image", None)
    json.dump(data, open(talks_p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"{n} of {len(data['talks'])} talks have their event's own picture"
          + (f"; dropped {len(shared)} shared default image(s)" if shared else ""))


if __name__ == "__main__":
    cmd, args = sys.argv[1], sys.argv[2:]
    if cmd == "todo":
        todo(*args)
    elif cmd == "merge":
        merge(args[0], args[1], args[2], args[3:])
    else:
        sys.exit(__doc__)
