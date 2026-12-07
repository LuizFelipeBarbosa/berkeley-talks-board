#!/usr/bin/env bash
# Rebuild the page from src/page.html + src/input.css (Tailwind v4, coss ui theme).
# Writes two files beside src/:
#   index.html     a full HTML document (doctype, charset, mobile viewport, Plausible
#                  Analytics, link-preview tags and icons) for the
#                  website (Netlify, berkeleytalks.com)
#   artifact.html  the same page without the document wrapper, for the claude.ai
#                  artifact, which adds its own
#   site.css       the same compiled CSS as a file, for the talk pages that
#                  tools/seo.py makes from src/talk.html (Tailwind scans that too)
# Only needed when the page's look or code changes. The daily data refresh does
# not run this: it only replaces talks.json.
#
# Usage: bash tools/build.sh [path-to-a-dir-with-node_modules/tailwindcss-cli]
set -euo pipefail
SITE="$(cd "$(dirname "$0")/.." && pwd)"
TW_DIR="${1:-${TMPDIR:-/tmp}/btb-tailwind}"
if [ ! -x "$TW_DIR/node_modules/.bin/tailwindcss" ]; then
  mkdir -p "$TW_DIR"
  (cd "$TW_DIR" && npm init -y >/dev/null && npm install --silent tailwindcss@4.1.11 @tailwindcss/cli@4.1.11)
fi
OUT_CSS="$(mktemp)"
# Tailwind resolves @import "tailwindcss" from node_modules, so build in a copy beside it.
mkdir -p "$TW_DIR/src" && cp "$SITE/src/input.css" "$SITE/src/page.html" "$SITE/src/talk.html" "$TW_DIR/src/"
(cd "$TW_DIR" && node_modules/.bin/tailwindcss -i src/input.css -o "$OUT_CSS" --minify)
python3 -I - "$SITE/src/page.html" "$OUT_CSS" "$SITE" <<'PY'
import sys, os
page, css, site = sys.argv[1:4]
html = open(page, encoding="utf-8").read()
style = open(css, encoding="utf-8").read().replace("</style", "<\\/style")
assert "/*__CSS__*/" in html, "placeholder missing"
body = html.replace("/*__CSS__*/", style, 1)
# Explicit <head> and <body>: Google's site verification looks for its tag inside a real <head>.
BODY = '\n<div class="isolate relative flex min-h-svh flex-col">'
assert body.count(BODY) >= 1, "body start missing"
head_part, body_part = body.split(BODY, 1)
doc = ('<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
       '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
       # Google Search Console ownership check for berkeleytalks.com (keep it, or the site un-verifies).
       '<meta name="google-site-verification" content="w5rImsVcxpiNw5wEwcj3ZfjhIfsQlQT-8etPztbPqdE" />\n'
       # Plausible Analytics (website only, not the claude.ai artifact).
       '<script defer data-domain="berkeleytalks.com" src="https://plausible.io/js/script.js"></script>\n'
       # Google Tag Manager (website only).
       "<!-- Google Tag Manager -->\n<script>(function(w,d,s,l,i){w[l]=w[l]||[];w[l].push({'gtm.start':\nnew Date().getTime(),event:'gtm.js'});var f=d.getElementsByTagName(s)[0],\nj=d.createElement(s),dl=l!='dataLayer'?'&l='+l:'';j.async=true;j.src=\n'https://www.googletagmanager.com/gtm.js?id='+i+dl;f.parentNode.insertBefore(j,f);\n})(window,document,'script','dataLayer','GTM-PNWH7MDR');</script>\n<!-- End Google Tag Manager -->\n"
       # Link previews in chats and social apps, and icons (og.png etc. come from tools/make_og.py).
       '<link rel="canonical" href="https://berkeleytalks.com/">\n'
       '<link rel="icon" type="image/png" href="/favicon.png">\n'
       '<link rel="apple-touch-icon" href="/apple-touch-icon.png">\n'
       '<meta name="theme-color" content="#ffffff">\n'
       '<meta property="og:type" content="website">\n'
       '<meta property="og:site_name" content="Berkeley Talks">\n'
       '<meta property="og:title" content="Berkeley Talks: every public talk at Berkeley">\n'
       '<meta property="og:description" content="Lectures, seminars and colloquia from across campus, on one page, refreshed every morning.">\n'
       '<meta property="og:url" content="https://berkeleytalks.com/">\n'
       '<meta property="og:image" content="https://berkeleytalks.com/og-2.png">\n'
       '<meta property="og:image:type" content="image/png">\n'
       '<meta property="og:image:width" content="1200">\n'
       '<meta property="og:image:height" content="630">\n'
       '<meta property="og:image:alt" content="Berkeley Talks: Every public talk at Berkeley, with a drawing of Sather Tower">\n'
       '<meta name="twitter:card" content="summary_large_image">\n'
       '<meta name="twitter:title" content="Berkeley Talks: every public talk at Berkeley">\n'
       '<meta name="twitter:description" content="Lectures, seminars and colloquia from across campus, on one page, refreshed every morning.">\n'
       '<meta name="twitter:image" content="https://berkeleytalks.com/og-2.png">\n'
       # Search engines: the site's name (talk pages and sitemap.xml come from tools/seo.py).
       '<script type="application/ld+json">{"@context":"https://schema.org","@type":"WebSite",'
       '"name":"Berkeley Talks","alternateName":"berkeleytalks.com","url":"https://berkeleytalks.com/",'
       '"description":"Every upcoming public lecture, seminar and colloquium at UC Berkeley on one page, refreshed every morning."}</script>\n') + head_part + "\n</head>\n<body>\n" + '<!-- Google Tag Manager (noscript) -->\n<noscript><iframe src="https://www.googletagmanager.com/ns.html?id=GTM-PNWH7MDR"\nheight="0" width="0" style="display:none;visibility:hidden"></iframe></noscript>\n<!-- End Google Tag Manager (noscript) -->' + BODY + body_part + "\n</body>\n</html>\n"
open(os.path.join(site, "artifact.html"), "w", encoding="utf-8").write(body)
open(os.path.join(site, "site.css"), "w", encoding="utf-8").write(open(css, encoding="utf-8").read())
open(os.path.join(site, "index.html"), "w", encoding="utf-8").write(doc)
print(f"built index.html and artifact.html: {len(html)//1024} KB markup + {len(style)//1024} KB css")
PY
rm -f "$OUT_CSS"
