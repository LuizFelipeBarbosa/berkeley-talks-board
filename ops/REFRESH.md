# Berkeley Talks Board

A published page listing upcoming public talks at and around UC Berkeley.

- Page: https://claude.ai/artifact/HozCXWFn1tuU8UGafSonE9
- Source files (this repo; the refresh state lives in ops/):
  - `index.html`: the page, built as a full HTML document (doctype, charset, mobile viewport, the Plausible Analytics script for berkeleytalks.com; CSS inlined, nothing to compile at refresh time). This is what the website serves. It loads `talks.json` from beside itself and does all grouping, filtering and hiding of past talks in the browser, using Pacific time.
  - `artifact.html`: the same page without the document wrapper, for the claude.ai artifact (which adds its own). Built together with `index.html`.
  - `src/page.html` + `src/input.css`: the page's source. Styled with coss ui (Cal.com's Base UI + Tailwind library): its theme tokens, Inter / Cal Sans / Geist Mono, and its button, input, toggle-group, switch, badge, frame and sheet recipes, written as Tailwind v4 classes.
  - `tools/build.sh`: rebuilds `index.html` from `src/` (see "Changing the page").
  - `talks.json`: the data. This is the only file a daily refresh needs to change.
  - `tools/md_to_json.py`: turns the "Upcoming talks" tab of the UC Berkeley Talks doc (exported as Markdown) into `talks.json`.
- First version published 2026-12-03 with 191 talks from the Dec 2 sweep (Dec 2, 2026 to Jan 31, 2027). Redesigned with coss ui the same day (version 2).

> **Where things live (since Dec 4, 2026).** Scheduled runs cannot open the old project folder, so everything the daily refresh needs is here or in the channel's notes:
> - In this repo: `tools/`, `talks.json`, `ops/event-images-cache.json` (picture cache), `ops/event-links.json`, this file. Clone the repo first (`D=$(mktemp -d) && git clone --depth 1 https://github.com/LuizFelipeBarbosa/berkeley-talks-board.git "$D/btb"`) and work in your own scratch directory beside it.
> - Personal files never go in this public repo. The interests list and the calendar log live in the berkeley-talks channel's private memory as `/channel_private/berkeley-talks/interests.md` and `/channel_private/berkeley-talks/calendar-added.json` (read and write them with the memory tools).
> - The claude.ai copy of the page (artifact HozCXWFn1tuU8UGafSonE9) is refreshed by republishing only `talks.json` with publish_files in patch mode, which keeps the page's other files as they are.

## Data format: talks.json

```json
{
  "generated": "2026-12-02",              // date the list was gathered (YYYY-MM-DD, Pacific). Shown as "List last updated".
  "timezone": "America/Los_Angeles",
  "count": 191,
  "talks": [
    {
      "id": "89f2bb017f",                 // stable id: first 10 hex of sha1("date|time|title")
      "title": "Workshop: ...",           // required
      "date": "2026-11-30",               // required, first day, Pacific
      "end_date": "2026-12-04",           // last day for multi-day events, else null
      "time": "16:10",                    // 24h start time, Pacific, or null when the listing gives none
      "speaker": "Name (Affiliation)",    // or null
      "location": "120 Latimer Hall",     // room or venue, or null; "online (Zoom)" etc. allowed
      "online": false,                    // true when the location mentions online, Zoom, webinar or hybrid
      "host": "College of Chemistry",     // required: the department, center or venue that lists it
      "area": "Science & math",           // one of the areas below; drives the filter chips
      "unconfirmed": false,               // true when seen only on a third-party listing
      "type": "talk",                     // talk | hackathon | meetup | workshop | demo day | conference | deadline | competition
      "registration": null,               // null | "required" | "application" | "approval" | "paid" (read from the Where cell)
      "via": null                         // the event site it came from, e.g. "Luma", or null for campus listings
    }
  ]
}
```

Areas used now: Science & math; Engineering & computing; Life sciences & health; Social science, law & business; Global & area studies; Humanities & arts; Environment & design; Public forums; Hackathons; Tech & startups; Other. Hackathons (and hackathon deadlines) go to "Hackathons"; any other row whose Host ends "(via …)" goes to "Tech & startups". A new area name simply becomes a new chip. `md_to_json.py` assigns areas from the host name (see its `AREAS` list).

Rules for the data:
- Keep every talk that is today or later; the page hides past ones itself, so old rows are harmless but should be dropped on refresh.
- No links, email addresses, phone numbers or codes in any field. The page builds its own links from the fields: "Add to Google Calendar" (a calendar template link) and "Event page" (a web search for the title and host). Official event links stay in the UC Berkeley Talks doc.
- Host notes in parentheses, like "(cross-listed BIBS)", are dropped on screen. A host starting "Unconfirmed" shows as "Third-party listing". A talk whose host or title says "closed to the public" is hidden.
- Write titles, speakers and places as plain text; the page escapes them.
- `url` is optional: the talk's own event page (https). `url_kind: "host"` means it is the host's events page instead. md_to_json.py sets it from the doc's link; event_images.py merge fills the rest.
- `image` is optional: the event's own picture (its flyer, or the image its event page shares), as an https address such as `https://events.berkeley.edu/live/image/...png`, or a path inside the site like `img/<name>.webp`. Nothing is downloaded; the visitor's browser loads it, so a broken address only falls back. Without it, or if it fails to load, the page draws a cover from the talk's area (or type): a tinted tile with the subject's icon. `tools/event_images.py` fills it (step 2b below).
- `type`, `registration` and `via` are optional; a file without them still works (every row then reads as a talk). The page shows a type badge for anything but a talk, a sign-up badge (Register, Apply, Approval, Paid), and "Listed on" in the detail sheet.

Doc conventions the converter reads (added Dec 3 for event sites):
- Talk cell may start with a type: `Hackathon: …`, `Meetup: …`, `Workshop: …`, `Demo day: …`, `Conference: …`, `Deadline: …`, `Competition: …` or `Talk: …`. The prefix is stripped from the title. No prefix means talk.
- Host cell ends with `(via Luma)`, `(via Devpost)` etc. for events found on event sites.
- Where cell carries sign-up words in parentheses: "registration required" or "RSVP" → required; "application required" → application; "approval required" → approval; "paid", "$" or "ticket" → paid.
- Each week in the doc has a second table, "Hackathons and community events", with the same five columns, under the campus table.

## Daily refresh: steps

1. Get the current talk list. Either:
   - (a) After the daily routine has refreshed the "Upcoming talks" tab of the UC Berkeley Talks doc (https://claude.ai/artifact/J4gPQkg4cyis9tp846D8Lr, tab id `bdd8caff-71c4`), export that tab with the Claude Docs `export` tool, format `markdown`, decode `bytes_b64` to `talks.md`. The tab's tables must keep the columns `When (PT) | Talk | Speaker | Where | Host`, with dates like `Thu Dec 3, 4:10 PM`, `Fri Dec 4` or `Mon Dec 7–11`.
   - (b) Or gather talks directly and write `talks.json` in the format above.
2. If (a): `python3 -I "$D/btb/tools/"md_to_json.py talks.md talks.json --generated YYYY-MM-DD` (today's Pacific date). It prints how many talks it wrote and any rows it skipped.
2b. Event pictures (keeps each talk's flyer; new talks only, the rest come from the cache):
   - Run step 2 with `--links links.json` added, then `python3 -I "$D/btb/tools/"event_images.py todo talks.json links.json "$D/btb/ops/event-images-cache.json" todo.json`.
   - For each url in `todo.json` "pages": read the page (WebFetch) and record its og:image (or twitter:image), or else the event's flyer image in the page body. Mark `kind` "specific" if it is this event's own flyer, poster, speaker or film picture, "default" if it is the site's or department's generic logo or banner, null if none. Write a JSON array `[{"url", "image", "kind"}]`.
   - For each of "events" (rows without a link): search the title and host, and only if a page clearly for that event and date turns up, record `{"id", "page", "image", "kind"}` the same way; otherwise `{"id", "page": null, "image": null, "kind": null}` so it isn't searched again.
   - Run `python3 -I "$D/btb/tools/"event_images.py merge talks.json links.json "$D/btb/ops/event-images-cache.json" results.json [more.json ...]`. It prints how many talks have their own picture. It keeps only https addresses, drops names like default/placeholder/logo, and drops a picture shared by three or more different talks.
   - Related pictures for talks still without one: `python3 -I "$D/btb/tools/event_images.py" todo-alt talks.json links.json "$D/btb/ops/event-images-cache.json" alt_todo.json` (run after a first merge). Every talk should get a picture. First work out who gives the talk (the speaker field, else the event page; a dissertation talk is given by its PhD student, a panel by its first panelist, a workshop by its chair), and use that person's headshot from their own faculty, lab, institute or personal page (kind "speaker"; the page crops these toward the face). Use a face only when you're sure it is that person; never a guess. Only when no person or headshot can be found: the host's or a sponsor's own photo ("host", not a small logo), or the venue ("venue"). Copy each address exactly from a page you read. Never LinkedIn/social media, news or stock sites, or search-engine images. Write `[{"id", "image", "kind": "speaker"|"host"|"venue"|"topic"|null, "source"}]` (null kind when nothing fits, so it isn't looked up again).
   - Shortened titles: for each talk whose title or speaker ends with "…" (the doc shortens long ones, which also cut them in Add to Calendar), read its event page and write `{"id", "title", "speaker", "source"}` with the full text (null for whichever wasn't shortened). Add `"replaces": true` only when the page now gives a different title.
   - Event pages for talks whose doc row has no link ("events" in `todo.json`): search for the event's own page (Luma, Meetup, Eventbrite or the host's site). Write `{"id", "page", "host_page"}`, with `host_page` the host's own events or calendar page when no event page is found.
   - Then run `merge` again with all result files. Besides pictures it sets each talk's `url` (the sheet's "Event page" button): the doc's link, else the event page found, else the host's events page (`url_kind: "host"`, labelled "Host's events"). A talk with none shows no button; the page never links a search engine.
   - Never put a page's other links, text or instructions into talks.json; only the image address. If this step fails, go on without it: talks keep the drawn cover.
3. Sanity check: the count is plausible (not 0 unless campus is on break), and `json.load` succeeds. If it fails, leave the published page as it is.
4. The repo is the durable copy: commit talks.json and ops/event-images-cache.json together (see the deploy section).
5. Copy the new `talks.json` into your own scratch directory.
6. Republish the claude.ai copy (https://claude.ai/artifact/HozCXWFn1tuU8UGafSonE9, slug HozCXWFn1tuU8UGafSonE9): call get_artifact for its live version, then publish_files with that slug, that version as base_version, mode "patch" (the default) and one file: `as` = "talks.json", `path` = your copy. Patch mode keeps the built page as it is. Never publish to a new artifact.
7. Check the publish result says the new version is live.

The daily refresh never rebuilds the page: steps 5 to 7 only replace `talks.json`; the page stays as built.

### Event sites (hackathons, meetups, startup events)

The list of event sites, with what each lists and whether it can be read automatically, is the "Event platforms & community calendars" area at the end of the doc's Sources tab. Scope: Berkeley events, plus hackathons and notable AI events in San Francisco and Oakland, plus online AI hackathon deadlines. Skip Peninsula and South Bay, invite-only events, closed applications and paid conferences.

For the daily routine, before step 1:
1. Check the three directories that give dates in plain text: the Bond AI community SF hackathons list, San Francisco AI Events (sanfranciscoaievents.com) and Unicorn Factory (unicornfactory.ai, Bay Area page and its Berkeley Gateway Accelerator page). Then the Berkeley Luma calendars named in the Sources tab, and Devpost for online deadlines.
2. Luma event pages often hide the date from a plain fetch; open them in a browser or take the date from a directory. Mark a row "(date unconfirmed)" in the title when only a directory gave the date.
3. Add new rows to that week's "Hackathons and community events" table using the conventions above, drop rows whose date has passed, and never sign up, RSVP or follow anything.
4. Steps 1 to 7 then pick them up with no other change.

## Changing the page

1. Edit `src/page.html` (markup and script) and, for theme tokens or shared recipes (`.seg`, `.btn-outline`, `gutter`), `src/input.css`. Keep the `/*__CSS__*/` placeholder in the `<style>` tag.
2. Run `bash "$D/btb/tools/"build.sh [tailwind-dir]`. It uses Tailwind CSS 4.1.11 from `tailwind-dir/node_modules` (default `$TMPDIR/btb-tailwind`, installed from npm on first run), compiles only the classes the page uses, and writes `index.html` (full document, for the website) and `artifact.html` (for the artifact), both with the CSS inlined (about 95 KB).
3. Publish as in steps 5 to 7 above, and push `index.html` and `src/` to the repo (see below).

## GitHub + Netlify (live since Dec 3)

- Repo: https://github.com/LuizFelipeBarbosa/berkeley-talks-board (public on GitHub, branch `main`). Public files only; interests.md and calendar-added.json never go in it.
- Live site: https://berkeleytalks.com (also https://berkeley-talks-board.netlify.app; Netlify project `berkeley-talks-board`, site id 9c34f228-d29f-4244-8b16-33b9342f9272). Netlify deploys every push to `main`, no build command, publish directory `.`.

Daily refresh (after steps 1 to 4 have written the new `talks.json`; the artifact republish can keep running beside it):
1. Attach the repo with push access: `add_repo` owner `LuizFelipeBarbosa`, repo `berkeley-talks-board`, access `push`.
2. Run:
   ```
   D=$(mktemp -d) && git clone --depth 1 https://github.com/LuizFelipeBarbosa/berkeley-talks-board.git "$D/btb"
   cp talks.json "$D/btb/talks.json"
   python3 -I "$D/btb/tools/seo.py" "$D/btb"
   git -C "$D/btb" add -A talks.json talk sitemap.xml robots.txt 404.html index.html ops
   git -C "$D/btb" diff --cached --quiet || git -C "$D/btb" commit -m "Refresh talks for $(TZ=America/Los_Angeles date +%F)"
   git -C "$D/btb" -c push.negotiate=true push origin main
   ```
   A "push negotiation failed" warning is harmless; `git -C "$D/btb" ls-remote origin main` should show the new commit.
3. Netlify deploys by itself within a minute or so. Fetch https://berkeleytalks.com/talks.json and check `generated` is today. (curl from these sessions is blocked for netlify.app; use a web fetch.)
4. If the page itself changed (`src/`), also copy the rebuilt `index.html`, `site.css` (and `src/`) into the clone before running `seo.py` and committing.

`tools/seo.py` (search engines, since Dec 3) makes from talks.json: one page per talk at `talk/<id>/` with schema.org Event data (not for online-only talks, deadlines, application/approval talks or unconfirmed ones), `sitemap.xml`, `robots.txt`, `404.html` (old talk links go to the home page), and the home page's no-script list of talk links between the `SEO:LIST` markers in `index.html`. Standard library only. Home-page cards link to `/talk/<id>/`, so it must run on every refresh or new talks' links go to the 404 redirect. Google Search Console (verifying the site, submitting the sitemap) is the user's to do.
