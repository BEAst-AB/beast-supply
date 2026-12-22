#!/usr/bin/env python3
"""Add the Google Analytics (GA4) tag to every generated HTML page.

Usage:
    python3 tools/add-analytics.py <site-dir> [--id G-XXXXXXXXXX]

The measurement ID is taken from --id or, if that is not given, from the
GA_ID environment variable. Without an ID nothing is changed, so branches
that should not be tracked build as before.

The tag is inserted just before the first </head> of each page. Pages that
already contain the tag are left as they are, so the script can be run
more than once. Only the Python standard library is used.
"""

import argparse
import os
import re
import sys

MARKER = "googletagmanager.com/gtag/js"
HEAD_END = re.compile(r"</head\s*>", re.IGNORECASE)
ID_FORMAT = re.compile(r"^G-[A-Z0-9]+$")

SNIPPET = """<!-- Google tag (gtag.js) -->
<script async src="https://www.googletagmanager.com/gtag/js?id={ga_id}"></script>
<script>
  window.dataLayer = window.dataLayer || [];
  function gtag(){{dataLayer.push(arguments);}}
  gtag('js', new Date());
  gtag('config', '{ga_id}');
</script>
"""


def process_file(path, snippet):
    """Return 'updated', 'present' or 'no-head' for one HTML file."""
    with open(path, "r", encoding="utf-8", errors="surrogateescape", newline="") as f:
        html = f.read()

    if MARKER in html:
        return "present"

    match = HEAD_END.search(html)
    if not match:
        return "no-head"

    html = html[: match.start()] + snippet + html[match.start():]
    with open(path, "w", encoding="utf-8", errors="surrogateescape", newline="") as f:
        f.write(html)
    return "updated"


def main():
    parser = argparse.ArgumentParser(description="Add the Google Analytics tag to generated HTML pages.")
    parser.add_argument("site_dir", help="Folder with the generated site, e.g. target/site")
    parser.add_argument("--id", dest="ga_id", default=os.environ.get("GA_ID", ""),
                        help="GA4 measurement ID (G-...). Defaults to the GA_ID environment variable.")
    args = parser.parse_args()

    ga_id = args.ga_id.strip()
    if not ga_id:
        print("add-analytics: no measurement ID given, skipping.")
        return 0
    if not ID_FORMAT.match(ga_id):
        print(f"add-analytics: '{ga_id}' does not look like a GA4 measurement ID (G-...), skipping.")
        return 0
    if not os.path.isdir(args.site_dir):
        print(f"add-analytics: folder '{args.site_dir}' not found, skipping.")
        return 0

    snippet = SNIPPET.format(ga_id=ga_id)
    counts = {"updated": 0, "present": 0, "no-head": 0}
    no_head = []

    for root, _dirs, files in os.walk(args.site_dir):
        for name in files:
            if not name.lower().endswith((".html", ".htm")):
                continue
            path = os.path.join(root, name)
            result = process_file(path, snippet)
            counts[result] += 1
            if result == "no-head":
                no_head.append(os.path.relpath(path, args.site_dir))

    print(f"add-analytics: {counts['updated']} pages updated, "
          f"{counts['present']} already had the tag, "
          f"{counts['no-head']} without </head> (not changed).")
    for path in no_head[:20]:
        print(f"  no </head>: {path}")
    if len(no_head) > 20:
        print(f"  ... and {len(no_head) - 20} more")
    return 0


if __name__ == "__main__":
    sys.exit(main())
