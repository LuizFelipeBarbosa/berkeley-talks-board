#!/usr/bin/env bash
# Rebuild the page from src/page.html + src/input.css (Tailwind v4, coss ui theme).
# Writes two files beside src/:
#   index.html     a full HTML document (doctype, charset, mobile viewport, Plausible
#                  Analytics) for the
#                  website (Netlify, berkeleytalks.com)
#   artifact.html  the same page without the document wrapper, for the claude.ai
#                  artifact, which adds its own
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
mkdir -p "$TW_DIR/src" && cp "$SITE/src/input.css" "$SITE/src/page.html" "$TW_DIR/src/"
(cd "$TW_DIR" && node_modules/.bin/tailwindcss -i src/input.css -o "$OUT_CSS" --minify)
python3 -I - "$SITE/src/page.html" "$OUT_CSS" "$SITE" <<'PY'
import sys, os
page, css, site = sys.argv[1:4]
html = open(page, encoding="utf-8").read()
style = open(css, encoding="utf-8").read().replace("</style", "<\\/style")
assert "/*__CSS__*/" in html, "placeholder missing"
body = html.replace("/*__CSS__*/", style, 1)
doc = ('<!doctype html>\n<html lang="en">\n<meta charset="utf-8">\n'
       '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
       # Plausible Analytics (website only, not the claude.ai artifact).
       '<script defer data-domain="berkeleytalks.com" src="https://plausible.io/js/script.js"></script>\n') + body + "\n</html>\n"
open(os.path.join(site, "artifact.html"), "w", encoding="utf-8").write(body)
open(os.path.join(site, "index.html"), "w", encoding="utf-8").write(doc)
print(f"built index.html and artifact.html: {len(html)//1024} KB markup + {len(style)//1024} KB css")
PY
rm -f "$OUT_CSS"
