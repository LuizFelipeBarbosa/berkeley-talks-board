#!/usr/bin/env python3
"""Convert the "Upcoming talks" tab of the UC Berkeley Talks doc (exported as
Markdown) into talks.json for the website.

Usage: python3 -I md_to_json.py talks.md talks.json [--generated YYYY-MM-DD]

Only needed when the data comes from that doc's tables. A daily run that
collects talks some other way can write talks.json directly (see README.md).
"""
import json, re, sys, hashlib, datetime as dt

MONTHS = {"Jan": 1, "Feb": 2, "Mar": 3, "Apr": 4, "May": 5, "Jun": 6, "Jul": 7,
          "Aug": 8, "Sep": 9, "Oct": 10, "Nov": 11, "Dec": 12}

# Ordered (keyword, area). First match on the lowercased host wins.
AREAS = [
    ("unconfirmed", "Other"),
    ("berkeley forum", "Public forums"),
    ("simons", "Engineering & computing"),
    ("electrical engineering", "Engineering & computing"),
    ("industrial engineering", "Engineering & computing"),
    ("civil", "Engineering & computing"),
    ("bioengineering", "Engineering & computing"),
    ("computing, data", "Engineering & computing"),
    ("school of information", "Engineering & computing"),
    ("citris", "Engineering & computing"),
    ("targeted machine learning", "Engineering & computing"),
    ("chemistry", "Science & math"), ("mathematics", "Science & math"),
    ("logic", "Science & math"), ("astronomy", "Science & math"),
    ("cosmology", "Science & math"), ("inpa", "Science & math"),
    ("space sciences", "Science & math"), ("atmospheric", "Science & math"),
    ("planetary", "Science & math"),
    ("molecular and cell", "Life sciences & health"),
    ("neuroscience", "Life sciences & health"),
    ("plant and microbial", "Life sciences & health"),
    ("integrative biology", "Life sciences & health"),
    ("metabolic", "Life sciences & health"),
    ("public health", "Life sciences & health"),
    ("optometry", "Life sciences & health"),
    ("computational biology", "Life sciences & health"),
    ("greater good", "Life sciences & health"),
    ("environmental design", "Environment & design"),
    ("environmental science", "Environment & design"),
    ("energy and resources", "Environment & design"),
    ("geography", "Environment & design"),
    ("european studies", "Global & area studies"),
    ("east asian", "Global & area studies"),
    ("latin american", "Global & area studies"),
    ("middle eastern", "Global & area studies"),
    ("south asia", "Global & area studies"),
    ("korean", "Global & area studies"), ("japanese", "Global & area studies"),
    ("jewish law", "Global & area studies"),
    ("economics", "Social science, law & business"),
    ("haas", "Social science, law & business"),
    ("law", "Social science, law & business"),
    ("population", "Social science, law & business"),
    ("personality", "Social science, law & business"),
    ("behavioral", "Social science, law & business"),
    ("governmental", "Social science, law & business"),
    ("societal", "Social science, law & business"),
    ("citrin", "Social science, law & business"),
    ("equity", "Social science, law & business"),
    ("race and gender", "Social science, law & business"),
    ("african american", "Social science, law & business"),
    ("reading & literature", "Social science, law & business"),
]
DEFAULT_AREA = "Humanities & arts"

# Event-platform rows (Luma, Eventbrite, Meetup, Devpost, club sites...) carry a
# type prefix in the Talk cell, e.g. "Hackathon: [Title](url)", and "(via Luma)"
# at the end of the Host cell. Campus talks have neither and stay type "talk".
TYPES = {"talk": "talk", "hackathon": "hackathon", "meetup": "meetup",
         "workshop": "workshop", "demo day": "demo day", "conference": "conference",
         "deadline": "deadline", "competition": "competition"}
TYPE_RE = re.compile(r"^(Talk|Hackathon|Meetup|Workshop|Demo day|Conference|Deadline|Competition):\s*", re.I)
VIA_RE = re.compile(r"\(via ([^)]+)\)\s*$", re.I)


def registration_for(where):
    w = (where or "").lower()
    if "application" in w or "apply" in w:
        return "application"
    if "approval" in w:
        return "approval"
    if "paid" in w or "$" in w or "ticket" in w:
        return "paid"
    if "registration" in w or "rsvp" in w or "register" in w:
        return "required"
    return None


def area_for(host, typ="talk", title=""):
    if typ == "hackathon" or (typ == "deadline" and "hack" in (host + " " + title).lower()):
        return "Hackathons"
    if VIA_RE.search(host):
        return "Tech & startups"
    h = host.lower()
    for kw, area in AREAS:
        if kw in h:
            return area
    return DEFAULT_AREA


def year_for(month, generated):
    # Dates carry no year; take the first occurrence on or after (generated - 60 days).
    y = generated.year
    if month < generated.month - 6:
        y += 1
    return y


def parse_when(s, generated):
    s = s.strip()
    m = re.match(r"^(?:\w{3}) (\w{3}) (\d+)(?:–(?:(\w{3}) )?(\d+))?(?:, (\d+):(\d+) (AM|PM))?$", s)
    if not m:
        raise ValueError(f"unparsed date: {s!r}")
    mon, day, mon2, day2, hh, mm, ap = m.groups()
    m1 = MONTHS[mon]
    d1 = dt.date(year_for(m1, generated), m1, int(day))
    end = None
    if day2:
        m2 = MONTHS[mon2] if mon2 else m1
        end = dt.date(year_for(m2, generated), m2, int(day2)).isoformat()
    time = None
    if hh:
        h = int(hh) % 12 + (12 if ap == "PM" else 0)
        time = f"{h:02d}:{mm}"
    return d1.isoformat(), end, time


def clean(cell):
    cell = cell.strip()
    return None if cell in ("—", "-", "") else cell


def main():
    src, out = sys.argv[1], sys.argv[2]
    generated = dt.date.today()
    if "--generated" in sys.argv:
        generated = dt.date.fromisoformat(sys.argv[sys.argv.index("--generated") + 1])
    talks = []
    links = {}
    for line in open(src, encoding="utf-8"):
        if not line.startswith("| ") or line.startswith("| When") or line.startswith("| ---"):
            continue
        cells = [c for c in line.rstrip("\n").split(" | ")]
        cells[0] = cells[0][2:]
        cells[-1] = cells[-1].rstrip(" |")
        if len(cells) != 5:
            print("skip:", line[:80], file=sys.stderr)
            continue
        when, talk, speaker, where, host = cells
        talk = talk.strip()
        typ = "talk"
        m = TYPE_RE.match(talk)
        if m:
            typ = TYPES[m.group(1).lower()]
            talk = talk[m.end():]
        lm = re.match(r"^\[(.*)\]\((https?://[^)\s]+)\)$", talk)
        title = lm.group(1) if lm else re.sub(r"^\[(.*)\]\((.*)\)$", r"\1", talk)
        date, end, time = parse_when(when, generated)
        host = host.strip()
        unconfirmed = "unconfirmed" in host.lower() or "unconfirmed" in title.lower()
        where_c = clean(where)
        online = bool(where_c and re.search(r"online|zoom|webinar|hybrid", where_c, re.I))
        via = VIA_RE.search(host)
        tid = hashlib.sha1(f"{date}|{time}|{title}".encode()).hexdigest()[:10]
        if lm:
            links[tid] = lm.group(2)
        talks.append({
            "id": tid, "title": title, "date": date, "end_date": end, "time": time,
            "speaker": clean(speaker), "location": where_c, "online": online,
            "host": host, "area": area_for(host, typ, title), "unconfirmed": unconfirmed,
            "type": typ, "registration": registration_for(where_c),
            "via": via.group(1).strip() if via else None,
            "url": lm.group(2) if lm and lm.group(2).startswith("https://") else None,
        })
    talks.sort(key=lambda t: (t["date"], t["time"] or "99:99", t["title"]))
    data = {"generated": generated.isoformat(), "timezone": "America/Los_Angeles",
            "count": len(talks), "talks": talks}
    json.dump(data, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"wrote {len(talks)} talks to {out}")
    if "--links" in sys.argv:
        # Event-page links by talk id, for tools/event_images.py. Not published.
        lp = sys.argv[sys.argv.index("--links") + 1]
        json.dump(links, open(lp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"wrote {len(links)} event links to {lp}")


if __name__ == "__main__":
    main()
