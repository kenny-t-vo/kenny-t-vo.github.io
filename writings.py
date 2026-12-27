#!/usr/bin/env python3
"""Turn writings/src/*.md into the pages under writings/.

    ./writings.py

Drop a markdown file in writings/src/ and run it. Pictures go in
writings/src/images/ and are referenced as images/name.jpg. A .docx is
converted first if pandoc is installed.

Front matter is optional:

    ---
    title: On something
    date: 2026-09-09
    standfirst: one line under the title
    ---

Without it the first heading becomes the title and the file's date is used.

`viewer: photobook` makes the piece a photographed book: photobook.py writes its
photographs into writings/<slug>/, and the text stands beside the closed book,
what comes before a line of *** at the front and what comes after it at the back.

Requires: pip3 install markdown
"""
import html
import os
import re
import shutil
import subprocess
import sys
from datetime import date, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "writings" / "src"
OUT = ROOT / "writings"

MONTHS = ["january", "february", "march", "april", "may", "june", "july",
          "august", "september", "october", "november", "december"]


def asset_version():
    """The asset ?v= from index.html."""
    m = re.search(r"\?v=(\d+)", (ROOT / "index.html").read_text())
    return m.group(1) if m else "1"


V = asset_version()

PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>kenny vo, {title}</title>
<meta name="description" content="{desc}">
<meta name="theme-color" content="#ffffff">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:type" content="article">
<meta property="og:image" content="https://kenny-t-vo.github.io/assets/social.png">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'><rect width='32' height='32' fill='%23fff'/><rect x='6' y='7' width='9' height='18' fill='%230000ee'/><rect x='17' y='7' width='9' height='18' fill='%230000ee'/></svg>">
<link rel="preload" as="font" type="font/woff2" href="{up}assets/fonts/HiepHoa35-Regular.woff2" crossorigin>
<link rel="preload" as="font" type="font/woff2" href="{up}assets/fonts/LongAn-Light.woff2" crossorigin>
<link rel="stylesheet" href="{up}assets/type.css?v={v}">
<link rel="stylesheet" href="{up}assets/writing.css?v={v}">
</head>
<body>
<div class="column">

  <nav class="masthead">
    <a class="invert" href="{home}">kenny vo.</a>
    {section}
  </nav>

{body}

</div>
</body>
</html>
"""


PHOTOBOOK = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>kenny vo, {title}</title>
<meta name="description" content="{desc}">
<meta name="theme-color" content="#1b110d">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:type" content="book">
<meta property="og:image" content="https://kenny-t-vo.github.io/writings/{slug}/social.jpg">
<meta property="og:url" content="https://kenny-t-vo.github.io/writings/{slug}/">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'><rect width='32' height='32' fill='%23fff'/><rect x='6' y='7' width='9' height='18' fill='%230000ee'/><rect x='17' y='7' width='9' height='18' fill='%230000ee'/></svg>">
<link rel="preload" as="font" type="font/woff2" href="../../assets/fonts/HiepHoa35-Regular.woff2" crossorigin>
<link rel="preload" as="font" type="font/woff2" href="../../assets/fonts/LongAn-Light.woff2" crossorigin>
<link rel="stylesheet" href="../../assets/type.css?v={v}">
<link rel="stylesheet" href="../../assets/photobook.css?v={v}">
<script>document.documentElement.classList.add("js")</script>
</head>
<body>

<main id="stage" class="stage" aria-label="{title}">
  <div id="photo" class="photo"><noscript><img src="photos/view/{first}.avif" alt="the closed book."></noscript><div class="table" style="background-image:url(photos/table.avif)"></div><div id="words" class="words"></div></div>
</main>

<article id="front" class="beside front">
  <h1>{title}</h1>
  <p class="dateline">{when}.</p>
{front}
  <p class="do"><a class="invert" href="#p1" data-go="1">open the book.</a></p>
</article>

<aside id="back" class="beside back away">
{back}
  <p class="do"><a class="invert" href="#cover" data-go="0">from the beginning.</a></p>
</aside>

<button class="edge edge--prev" id="prev" aria-label="back a page."><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M15 4 7 12l8 8"/></svg></button>
<button class="edge edge--next" id="next" aria-label="on a page."><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 4l8 8-8 8"/></svg></button>

<header class="bar bar--top">
  <a class="invert" href="../../">kenny vo.</a>
  <a class="invert" href="../">writings.</a>
</header>

<footer class="bar bar--bottom">
  <div class="tools">
    <button id="list" class="tool invert" aria-label="index of the pages (g).">index.</button>
    <button id="zoom" class="tool invert" aria-label="closer (z).">zoom.</button>
    <button id="full" class="tool invert" aria-label="fullscreen (f).">full.</button>
    <button id="one" class="tool invert" hidden>one page.</button>
  </div>
  <div class="counter" aria-live="polite"><b id="folio">cover</b> / {pages}.</div>
</footer>

<p id="hint" class="hint" data-touch="swipe to turn · tap to come closer · hold on words to copy them">scroll or press → to turn · click to come closer · drag over words to copy them</p>
<p id="turn" class="hint turn away" aria-hidden="true">turn your phone.</p>

<div id="index" class="index" role="dialog" aria-modal="true" aria-label="index of the pages." hidden>
  <button id="shut" class="index__close tool invert">close.</button>
  <div id="index-in" class="index__in"></div>
</div>

<script src="book.js?v={v}"></script>
<script src="../../assets/photobook.js?v={v}"></script>
</body>
</html>
"""


def read_front_matter(text):
    """Split the leading --- block off, as plain key: value lines."""
    meta = {}
    if text.startswith("---"):
        end = text.find("\n---", 3)
        if end != -1:
            for line in text[3:end].strip().splitlines():
                if ":" in line:
                    k, _, v = line.partition(":")
                    meta[k.strip().lower()] = v.strip()
            text = text[end + 4:]
    return meta, text.lstrip("\n")


def figures(markup):
    """A paragraph holding only an image becomes a figure, with the image's
    title as its caption. The title is matched separately: inside the img
    pattern a lazy prefix swallows it and the group comes back empty."""
    def swap(m):
        img = m.group(1)
        cap = re.search(r'title="([^"]*)"', img)
        caption = f"\n<figcaption>{cap.group(1)}</figcaption>" if cap else ""
        return f"<figure>{img}{caption}</figure>"
    return re.sub(r'<p>(<img[^>]*/?>)</p>', swap, markup)


def to_markdown(path):
    """Markdown as written, or converted out of a .docx by pandoc."""
    if path.suffix.lower() != ".docx":
        return path.read_text(encoding="utf-8")
    if not shutil.which("pandoc"):
        print(f"  ! {path.name} needs pandoc:  brew install pandoc")
        return None
    return subprocess.run(
        ["pandoc", "--wrap=none", "-t", "markdown_strict+footnotes", str(path)],
        capture_output=True, text=True, check=True).stdout


def display_date(iso):
    try:
        d = datetime.strptime(iso, "%Y-%m-%d").date()
    except (ValueError, TypeError):
        return iso or ""
    return f"{d.day} {MONTHS[d.month - 1]} {d.year}"


def build_photobook(slug, meta, body):
    """A photographed book: its viewer, with the text beside the closed book."""
    import json
    import markdown

    data = OUT / slug / "book.js"
    if not data.is_file():
        sys.exit(f"{slug} has no photographs yet: photobook.py <folder> writings/{slug}")
    book = json.loads(data.read_text(encoding="utf-8").removeprefix("window.BOOK=").rstrip().rstrip(";"))
    front, _, back = body.partition("\n***\n")
    text = [markdown.markdown(t, extensions=["smarty", "attr_list"]) for t in (front, back)]
    title, stand = meta["title"], meta.get("standfirst", "")
    page = PHOTOBOOK.format(
        title=html.escape(title), desc=html.escape(stand or title), slug=slug, v=V,
        when=meta.get("when") or display_date(meta["date"]), front=text[0], back=text[1],
        first=book["photos"][0]["id"], pages=book["pages"])
    return {"slug": slug, "title": title, "iso": meta["date"], "stand": stand, "html": page}


def build_piece(path, md):
    import markdown

    meta, body = read_front_matter(md)
    if meta.get("viewer") == "photobook":
        return build_photobook(path.stem, meta, body)
    # the back link is ↩ with the text presentation selector: iOS draws the bare
    # arrow as an emoji, and neither face has the glyph, so it comes from fallback
    conv = markdown.Markdown(extensions=["footnotes", "tables", "attr_list",
                                         "smarty", "sane_lists"],
                             extension_configs={"footnotes": {
                                 "BACKLINK_TEXT": "&#8617;&#xFE0E;"}})
    markup = figures(conv.convert(body))
    # images/ sits beside the pieces, and a piece is a directory deeper
    markup = markup.replace('src="images/', 'src="../images/')
    markup = markup.replace('href="images/', 'href="../images/')

    title = meta.get("title")
    if not title:
        m = re.search(r"<h1[^>]*>(.*?)</h1>", markup, re.S)
        title = re.sub(r"<[^>]+>", "", m.group(1)) if m else path.stem
        markup = re.sub(r"<h1[^>]*>.*?</h1>", "", markup, count=1, flags=re.S)

    iso = meta.get("date") or date.fromtimestamp(path.stat().st_mtime).isoformat()
    stand = meta.get("standfirst", "")

    head = [f"  <h1>{html.escape(title)}</h1>"]
    if iso:
        head.append(f'  <p class="dateline">{display_date(iso)}.</p>')
    if stand:
        head.append(f'  <p class="standfirst">{html.escape(stand)}</p>')

    page = PAGE.format(
        title=html.escape(title),
        desc=html.escape(stand or title),
        up="../../", v=V, home="../../",
        section='<a class="invert" href="../">writings.</a>',
        body="\n".join(head) + f"\n\n  <article>\n{markup}\n  </article>",
    )
    return {"slug": path.stem, "title": title, "iso": iso,
            "stand": stand, "html": page}


def build_index(pieces):
    if pieces:
        rows = []
        for p in pieces:
            about = (f'\n      <p class="about">{html.escape(p["stand"])}</p>'
                     if p["stand"] else "")
            rows.append(
                f'    <li>\n'
                f'      <div class="row">'
                f'<a class="name invert" href="{p["slug"]}/">{html.escape(p["title"])}</a>'
                f'<span class="when">{display_date(p["iso"])}.</span></div>'
                f'{about}\n    </li>')
        body = ('  <h1>writings.</h1>\n\n  <ul class="pieces">\n'
                + "\n".join(rows) + "\n  </ul>")
    else:
        body = '  <h1>writings.</h1>\n\n  <p class="empty">nothing here yet.</p>'

    return PAGE.format(
        title="writings.", desc="essays and notes.",
        up="../", v=V, home="../",
        section="",          # the h1 names the section
        body=body,
    )


def main():
    # src is a symlink to the mirai volume; unmounted, every piece would be removed
    if not SRC.is_dir():
        sys.exit(f"{SRC} is not reachable, is the mirai volume mounted?")
    sources = sorted(p for p in SRC.iterdir()
                     if p.suffix.lower() in (".md", ".markdown", ".docx")
                     and not p.name.startswith(("_", ".")))   # _name.md is a draft, ._name.md is macOS metadata

    pieces = []
    for path in sources:
        md = to_markdown(path)
        if md is None:
            continue
        piece = build_piece(path, md)
        target = OUT / piece["slug"]
        target.mkdir(parents=True, exist_ok=True)
        (target / "index.html").write_text(piece["html"], encoding="utf-8")
        pieces.append(piece)
        print(f"  {piece['slug']}/  {piece['title']}")

    pieces.sort(key=lambda p: p["iso"], reverse=True)
    (OUT / "index.html").write_text(build_index(pieces), encoding="utf-8")

    src_img = SRC / "images"
    if src_img.is_dir():
        dest = OUT / "images"
        shutil.rmtree(dest, ignore_errors=True)
        shutil.copytree(src_img, dest, copy_function=shutil.copyfile,   # the volume's modes are rwx------
                        ignore=shutil.ignore_patterns("._*", ".DS_Store"))
        n = sum(1 for p in dest.rglob("*") if p.is_file() and not p.name.startswith("."))
        print(f"  images/  {n} file(s)")

    # remove pieces whose source is gone
    live = {p["slug"] for p in pieces}
    for d in OUT.iterdir():
        if d.is_dir() and d.name not in ("src", "images") and d.name not in live:
            shutil.rmtree(d)
            print(f"  removed {d.name}/ (no source)")

    print(f"→ {len(pieces)} piece(s)")


if __name__ == "__main__":
    main()
