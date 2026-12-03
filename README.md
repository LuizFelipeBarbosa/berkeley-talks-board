# Berkeley Talks Board

Every upcoming public talk at UC Berkeley on one page: lectures, seminars and colloquia gathered from department, center and museum calendars and refreshed every morning.

An independent list, not affiliated with UC Berkeley. Rooms and times change, so check the host's page before you go.

## What's here

- `index.html`: the page, already built as a full HTML document (CSS inlined). It loads `talks.json` from beside itself and does the grouping, filtering and hiding of past talks in the browser, in Pacific time.
- `talks.json`: the data.
- `talk/<id>/`, `sitemap.xml`, `robots.txt`, `404.html`: made from `talks.json` by `tools/seo.py` (see Search engines below). A daily refresh changes these and `talks.json`.
- `site.css`: the page's compiled CSS as a file, for the talk pages.
- `src/page.html`, `src/input.css`, `src/talk.html`: the page's and a talk page's source, styled with [coss ui](https://coss.com/ui) tokens and recipes on Tailwind CSS v4.
- `tools/build.sh`: rebuilds `index.html` from `src/` (it also writes `artifact.html`, a copy without the document wrapper, which isn't kept here).
- `tools/md_to_json.py`: turns a Markdown table of talks into `talks.json` (with `--links`, also writes each talk's event page).
- `tools/event_images.py`: fills each talk's `image` (the event's own picture, else the speaker's headshot, else the host's or the venue's photo; `image_kind` says which, and speaker photos are cropped toward the face), restores titles the source shortened with "…", and `url` (the event's own page, else the host's events page), keeping a cache so only new talks are looked up.
- `netlify.toml`: Netlify serves the repo root as is, with no build step.

## talks.json

```json
{
  "generated": "2026-12-02",
  "timezone": "America/Los_Angeles",
  "count": 191,
  "talks": [
    {
      "id": "89f2bb017f",
      "title": "Workshop: ...",
      "date": "2026-11-30",
      "end_date": "2026-12-04",
      "time": "16:10",
      "speaker": "Name (Affiliation)",
      "location": "120 Latimer Hall",
      "online": false,
      "host": "College of Chemistry",
      "area": "Science & math",
      "unconfirmed": false
    }
  ]
}
```

Optional fields: `url` (the event's own page, opened by the "Event page" button; with `url_kind: "host"` it is the host's events page), `type` (talk, hackathon, meetup, workshop, demo day, conference, deadline, competition), `registration` (required, application, approval, paid), `via` (the event site it came from) and `image`, the event's own picture (its flyer or the image its event page shares) as an https address, or a path inside the site such as `img/<name>.webp`. Images are not downloaded; the browser loads them, and talks without one (or whose image fails to load) get a drawn cover in their area's colour and icon.

`date` is the first day (Pacific), `end_date` the last day of a multi-day event or `null`, `time` a 24-hour start time or `null`. `id` is the first 10 hex digits of `sha1("date|time|title")`. No links, emails, phone numbers or codes go in any field; the page builds its own calendar and search links from the fields.

## Updating the list

Replace `talks.json`, run `python3 -I tools/seo.py .`, then commit everything it changed (`git add -A talks.json talk sitemap.xml robots.txt 404.html index.html`) and push to `main`. Netlify publishes the new list within a minute or so.

## Changing the page

Edit `src/`, run `bash tools/build.sh`, then `python3 -I tools/seo.py .` (the build resets the home page's no-script list), and commit the rebuilt `index.html`, `site.css` and talk pages.

Analytics: `index.html` loads Plausible Analytics (`data-domain="berkeleytalks.com"`), added by `tools/build.sh`. No cookies.

Link previews: `og-2.png` (1200x630; `og.png` is the same picture under its old name) is the picture chats and social apps show for a shared link, with `apple-touch-icon.png` and `favicon.png`. They are drawn by `tools/make_og.py` (give the picture a new name whenever it changes, since chat apps keep old previews by address) (Pillow; pass the Cal Sans .ttf from Google Fonts and an output folder), and `tools/build.sh` adds the Open Graph and Twitter card tags to `index.html`.

## Search engines

- Each talk gets its own page at `/talk/<id>/` with its title, time, place, speaker, host, picture and a link to the event page, plus schema.org `Event` data so Google can show it in event results. Google's event rules leave out online-only talks, deadlines, talks by application or approval, and unconfirmed ones, so those pages have no `Event` data. Each page also has `BreadcrumbList` data.
- Cards on the home page link to these pages (a plain click still opens the talk on the home page), and the home page carries a no-script list of the same links, `WebSite` data, a title and a description.
- `sitemap.xml` lists the home page and every talk page; `robots.txt` points to it. A talk page that's gone redirects to the home page via `404.html`.
- All of this comes from `python3 -I tools/seo.py <site-folder>` (standard library only).
