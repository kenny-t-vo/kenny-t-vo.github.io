"""Photographs of a book → the sizes and the data its viewer reads.

    python photobook.py <folder> <dir>      with a Pillow that writes AVIF, 11.3 or later

<folder> holds `full size/` (NN*.jpg, one shared frame), `website/text.json`
(the book's words at their places in each photograph) and `website/book.json`
(what each photograph shows, the chapters, the frame, the link preview's picture, where
the table is bare). Writes photos/thumb, view and full, photos/table.avif through table.py,
book.js, text.json and social.jpg into <dir>. A photograph already done is skipped, so
delete its files to make it again.
"""
import json
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image, ImageFilter

import table

# width, avif quality, sharpening after the resize (radius px, percent)
TIERS = {"thumb": (480, 60, (.5, 60)), "view": (2800, 72, (.6, 45)), "full": (4500, 70, None)}


def write(job):
    src, out, tiers = job
    im = None
    for name, (w, q, sharp) in TIERS.items():
        dest = out / "photos" / name / f"{src.stem[:2]}.avif"
        if name not in tiers or dest.exists():
            continue
        im = im or Image.open(src).convert("RGB")
        small = im.resize((w, round(w * im.height / im.width)), Image.LANCZOS)
        if sharp:
            small = small.filter(ImageFilter.UnsharpMask(sharp[0], sharp[1], 0))
        dest.parent.mkdir(parents=True, exist_ok=True)
        # 4:4:4 keeps the thread and the coloured lines; no profile, so it reads as srgb
        part = dest.with_suffix(".part")        # a run cut short leaves no half-made file to skip
        small.save(part, format="AVIF", quality=q, subsampling="4:4:4", speed=4, icc_profile=b"")
        part.replace(dest)
    return src.stem


def main():
    src, out = Path(sys.argv[1]), Path(sys.argv[2])
    book = json.loads((src / "website" / "book.json").read_text(encoding="utf-8"))
    ids = {p["id"] for p in book["photos"]}
    files = [f for f in sorted((src / "full size").glob("*.jpg")) if f.stem[:2] in ids]
    if missing := ids - {f.stem[:2] for f in files}:
        sys.exit(f"no photograph for {', '.join(sorted(missing))}")
    out.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(4) as pool:
        for _ in pool.map(write, [(f, out, TIERS) for f in files]):
            pass
    bare, dest = book.pop("bare"), out / "photos" / "table.avif"
    if not dest.exists():
        table.make({f.stem[:2]: f for f in files}, bare, dest)
    preview, top = book.pop("preview")          # a photograph, and where 1200 x 630 is cut from it, as a fraction of its height
    im = Image.open(next((src / "full size").glob(f"{preview}*.jpg"))).convert("RGB")
    im = im.crop((0, round(top * im.height), im.width, round(top * im.height + im.width * 630 / 1200)))
    im.resize((1200, 630), Image.LANCZOS).filter(ImageFilter.UnsharpMask(.6, 45, 0)).save(out / "social.jpg", quality=88)
    book |= {"view": TIERS["view"][0], "full": TIERS["full"][0]}
    (out / "book.js").write_text("window.BOOK=" + json.dumps(book, ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8")
    shutil.copyfile(src / "website" / "text.json", out / "text.json")
    for name in TIERS:
        size = sum(f.stat().st_size for f in (out / "photos" / name).glob("*.avif"))
        print(f"  {name}  {len(files)} photographs, {size / 1e6:.0f} MB")


if __name__ == "__main__":
    main()
