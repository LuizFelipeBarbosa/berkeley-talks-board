#!/usr/bin/env bash
# Rebuild index.html from src/page.html + src/input.css (Tailwind v4, coss ui theme).
# Only needed when the page's look or code changes. The daily data refresh does
# not run this: it republishes the built index.html with a new talks.json.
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
python3 -I - "$SITE/src/page.html" "$OUT_CSS" "$SITE/index.html" <<'PY'
import sys
page, css, out = sys.argv[1:4]
html = open(page, encoding="utf-8").read()
style = open(css, encoding="utf-8").read().replace("</style", "<\\/style")
assert "/*__CSS__*/" in html, "placeholder missing"
open(out, "w", encoding="utf-8").write(html.replace("/*__CSS__*/", style, 1))
print(f"built {out}: {len(html)//1024} KB markup + {len(style)//1024} KB css")
PY
rm -f "$OUT_CSS"
