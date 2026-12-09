#!/usr/bin/env python3
"""Regenerate llms.txt from the built site.

Derived from _site so titles, URLs and descriptions cannot drift from what is
actually published. Run via `make llms` (which `make build` also does).
"""
import html
import pathlib
import re
import sys
from urllib.parse import urlparse

ROOT = pathlib.Path(__file__).resolve().parent.parent
SITE = ROOT / "_site"
OUT = ROOT / "llms.txt"
ORIGIN = "https://www.zoubinirani.com"

TITLE_PREFIX = "Zoubin Irani | "      # matches site.title in _config.yml


def production_url(url):
    """Force the canonical origin: a serve build makes these localhost URLs."""
    parsed = urlparse(url)
    return ORIGIN + (parsed.path or "/")


def strip_comments(text):
    return re.sub(r"<!--.*?-->", "", text, flags=re.S)


def page_meta(path):
    """(title, canonical, description) for one built page, or None for redirect stubs."""
    h = strip_comments(path.read_text(encoding="utf-8"))
    title = re.search(r"<title>" + re.escape(TITLE_PREFIX) + r"([^<]+)</title>", h)
    canon = re.search(r'<link rel="canonical" href="([^"]+)"', h)
    desc = re.search(r'<meta name="description" content="([^"]+)"', h)
    if not (title and canon):
        return None                      # redirect stub, or a layout without head
    return (html.unescape(title.group(1)).strip(),
            production_url(canon.group(1)),
            html.unescape(desc.group(1)).strip() if desc else "")


def main():
    if not SITE.is_dir():
        sys.exit("_site is missing. Run `make build` first.")

    posts = []
    for path in SITE.glob("writing/*/*/*/*/index.html"):
        meta = page_meta(path)
        if meta:
            posts.append(meta)
    posts.sort(key=lambda p: p[1], reverse=True)

    tags = []
    for path in sorted(SITE.glob("tags/*/index.html")):
        slug = path.parent.name
        meta = page_meta(path)
        if meta:
            tags.append((meta[0], f"{ORIGIN}/tags/{slug}/"))     # meta[0] is the page title

    if not posts:
        sys.exit(
            "No posts matched in _site. Refusing to write an empty llms.txt.\n"
            f"Pages are only counted when their <title> starts with {TITLE_PREFIX!r}; "
            "if site.title in _config.yml changed, update TITLE_PREFIX here."
        )

    lines = [
        "# Zoubin Irani",
        "",
        "> Staff Software Engineer in Toronto working on data platforms and distributed",
        "> systems. Writes about data engineering, cloud cost control, AI in engineering",
        "> practice, and technical leadership.",
        "",
        f"Personal site: {ORIGIN}/",
        "Tagline: systems, engineering, data.",
        "",
        "## Writing",
        "",
    ]
    for title, url, desc in posts:
        lines.append(f"- [{title}]({url})" + (f": {desc}" if desc else ""))

    lines += [
        "",
        "## Key pages",
        "",
        f"- [Home / about]({ORIGIN}/): bio, background, and recent writing",
        f"- [All writing]({ORIGIN}/writing/): every post in one list",
        f"- [Resume]({ORIGIN}/resume/): PDF, plus a download link",
        f"- [Resume PDF]({ORIGIN}/assets/ZoubinIrani_Resume.pdf): direct file",
        "",
        "## Topics",
        "",
    ]
    for label, url in tags:
        lines.append(f"- [{label}]({url})")

    lines += [
        "",
        "## Feeds and contact",
        "",
        f"- [Atom feed]({ORIGIN}/feed.xml)",
        "- [Email](mailto:zoubinirani@gmail.com)",
        "- [LinkedIn](https://www.linkedin.com/in/zoubinirani/)",
        "- [GitHub](https://github.com/zoubinirani)",
        "",
    ]

    text = "\n".join(lines)
    OUT.write_text(text, encoding="utf-8")
    # Jekyll copies the repo file into _site before this runs, so write that copy
    # too or local previews serve the previous version.
    (SITE / "llms.txt").write_text(text, encoding="utf-8")
    print(f"llms.txt: {len(posts)} posts, {len(tags)} tags, {len(lines)} lines")


if __name__ == "__main__":
    main()
