# kenny vo.

My site, at <https://kenny-t-vo.github.io/>. Some photos, work, writing, cv, more
soon.

## Layout

```
index.html            home: the four sections and links elsewhere
assets/type.css       shared: faces, sizes, colours, the hover band
assets/style.css      the PDF viewer; tunable values at the top
assets/app.js         the PDF viewer: pairing, fit-to-window, zoom lens, index
assets/writing.css    the writing pages
assets/photobook.css  the photographed book
assets/photobook.js   the photographed book: turning, zoom, the words over the print, index
assets/fonts/         Hiep Hoa 35 and Long An, with their licences
assets/social.png     share card
photography/          book shell; book.js and pages/ are generated
work/                 same, for the work samples
cv/
  index.html          builds itself from pages.js
  pages.js            generated: page count, aspect, links
  pages/              generated: one lossless tier
  Vo_Kenny_CV.pdf     generated: copy for the download link
writings/
  src/                untracked symlink to the writing folder on an external drive:
                      markdown, one file per piece; images in src/images/
  index.html          generated: the list
  <slug>/index.html   generated: one piece
  <slug>/photos/      generated, for a photographed book, with book.js, text.json and social.jpg
  images/             generated: copy of src/images/
build.sh              PDF → page images
writings.py           markdown → writing pages
photobook.py          photographs of a book → sizes and data for its viewer
table.py              the table past the edges of that book's photographs
linkmap.py            PDF link annotations → rects as fractions of a leaf
```

## PDFs

The PDFs themselves are not served, apart from the cv's download copy.
`build.sh <pdf> <dir>` renders every page to WebP. `photography` and `work` get
three tiers:

| tier | width | use | photography | work |
|---|---|---|---|---|
| `pages/view/` | 1400 px | the spread | 5.3 MB | 3.0 MB |
| `pages/full/` | 2600 px | zoom | 18 MB | 8.1 MB |
| `pages/thumb/` | 320 px | index grid, blur-up placeholder | 272 KB | 196 KB |

A spread loads about 350 KB, and the neighbouring spreads prefetch. The page shape
sets the pairing:

- Portrait pages (photography, 32 leaves): 1 alone as the cover, then 2–3, 4–5 …
  30–31, then 32 alone.
- Landscape 2-ups (work, 16 leaves): each page is cut down the middle and paired
  back 1–2, 3–4 …, so narrow screens can show one leaf at a time.

`book.js` records the leaf count, aspect and pairing. `cv` instead gets one
lossless 2000 px tier, which is sharper and smaller than lossy for type, plus
`pages.js` and a copy of the PDF. `build.sh` writes only inside the directory it
is given.

Needs `brew install poppler webp` and `pip3 install pillow pypdf`.

### Links

Rasterising drops a PDF's link annotations, so `linkmap.py` reads them with pypdf
and the viewers lay transparent anchors back over the image. Rects are clipped per
leaf; a link across the gutter becomes two. InDesign places link rects on the text
frame, so the build re-centres each one on the ink underneath it and renders an
inverted blue copy of that patch to show on hover. There are 14 links across the
three documents and the patches total 56 KB. Links work in the reading view, not in
the zoom lens. Without pypdf the build still runs and prints a warning.

### Reading

| | |
|---|---|
| `←` `→` `space` | turn |
| click, or `Z` | zoom at full resolution; drag to pan, scroll to zoom |
| `G` | index |
| `F` | fullscreen |
| `Home` / `End` | first / last |
| swipe | turn, on touch |

Narrow or portrait windows show one leaf at a time. `#p12` in the URL opens at
leaf 12.

### Tuning

The top of `assets/style.css` holds the viewer's variables: gutter crease strength
and width, ground colour, page hairline, frame margin, and `--idle-after`, which
`app.js` reads. The crease is set per book:

```css
body[data-book="photography"]{ --gutter-strength:.25; }
body[data-book="cv"]         { --gutter-strength:.25; }
body[data-book="work"]       { --gutter-strength:0; }
```

Work is off because its spreads were drawn flat.

## The photographed book

`writings/where-the-house-still-stands/` goes through photographs of a bound book.
Every photograph shares one 3:2 frame, 15.7 inches wide on the table, so a page turns
in place. `photobook.py <folder> <dir>` makes three AVIF sizes, 4:4:4 so the thread
and the coloured lines keep their edges:

| tier | width | use | size |
|---|---|---|---|
| `photos/view/` | 2800 px | the opening | 47 MB |
| `photos/full/` | 4500 px | zoom, and windows that need more than the view | 120 MB |
| `photos/thumb/` | 480 px | index grid, placeholder | 1 MB |
| `photos/table.avif` | 2800 px | the table past the photograph's edges | 0.4 MB |

An opening loads about 550 KB, and the next three and the one before prefetch.

Windows are wider and taller than 3:2, so `table.py` carries the table on past the
photograph: patches of the bare wood in the two photographs of the closed book, cut
together where they match best (image quilting), under the light of the photograph's own
edge. A patch is taken again as seldom as its dust would be noticed, and one with a long
scratch or a big chip is laid once. The table goes half a width past each side and two fifths of a height above and below,
then fades into `--table`. The photographs' edges fade out into it, more widely at the
lower left, where a hand comes in. Right under the words that lie on it the wood is
softened in its own colour (`backdrop-filter`), since a speck beside a letter reads as
an accent.

The words over the print are the book's own text, not OCR. `text.json` holds each
line's place, width, size and tilt in its photograph, found by matching the
photographed page to the book's PDF, and the viewer lays it there clear. Copying joins
lines back into paragraphs and hyphenated words back into words.

The keys are the PDF viewer's, with `+`, `-` and `Esc` for zoom. Scrolling turns too,
and pinching zooms. A window taller than it is wide shows a page at a time. `#p46`
opens page 46. AVIF needs Safari 16, Chrome 85 or Firefox 93.

On a phone held upright the closed book stands and the open one lies on its side, the
whole page turned a quarter by CSS, so an opening fills the screen once the phone is
turned, with its rotation locked or not. `one page.` keeps to upright single pages. An
iPhone's browser can neither go full screen nor turn the screen itself; on Android
`full.` does both.

`photobook.py` needs a Pillow that writes AVIF (11.3 or later), and `table.py` NumPy
and SciPy.

## Writing

`writings.py` builds every `.md` in `writings/src/` into `writings/<filename>/` and
rebuilds the index, newest first. A `.docx` is converted first if pandoc is
installed. `_name.md` is a draft and is skipped, as are `._` metadata files. Deleting a
source removes its page on the next run. `writings/src` is a symlink to a folder on an
external drive and is not committed; when the drive is not mounted the script exits
before building or removing anything.

Front matter, all optional:

```
---
title: on drawing.
date: 2026-09-09
standfirst: one line under the title.
---
```

Without it the first heading is the title and the file's modification date is the
date. Images go in `writings/src/images/`, in a subfolder per piece if there are
many, and are written `![alt](images/name.jpg "caption")`. An image alone in a
paragraph becomes a figure with that caption. Footnotes, links, quotes, lists,
tables and code all render. Needs `pip3 install markdown`.

`viewer: photobook` makes the piece a photographed book. Its text stands beside the
closed book: what comes before a line of `***` at the front, what comes after it at
the back. `when: december 2026` replaces the day in the page's own date.

## Type

Hiep Hoa 35 for titles and the wordmark, Long An for everything else, including
folios and labels. Both are my own faces, Hiep Hoa from Redaction and Long An from
STIX Two Text, SIL OFL, self-hosted in `assets/fonts/` as Latin and Vietnamese
subsets with their licences. The body is Long An Light, declared as weight 400,
with its Light Italic and its Semibold at 600. Until the files load, the stack
shows Times New Roman set to Long An's width and line metrics. Long An at tracking
0 sets as Plantin Light did at -10, so `--track` is 0.

`assets/type.css` has six sizes, `--t1` to `--t6`: 22 / 16 / 14 / 12.5 / 11 /
10.5 px. Spacing is `--s0` to `--s5`: 3 / 6 / 12 / 22 / 40 / 72 px. Every rule, page
edge and focus ring is `--hair`: .5px on a 2x screen and 1px on 1x. Safari draws that
as one device pixel; Chrome rounds borders up to a whole pixel and thins only the page
edge, which is a box-shadow. Figures take the body face with tabular numerals. The
hover band is an absolutely positioned pseudo-element, so hovering never reflows a
line.

## Caching

Every page links its CSS and JS with `?v=N`. GitHub Pages caches HTML and assets
separately for ten minutes, so after editing anything in `assets/` N has to go up
on every page, or a returning visitor gets new HTML against old CSS. The bump
command is in UPDATING.md.

## Deploying

This is the user-site repo, so Pages serves `main` at the root of
`kenny-t-vo.github.io`. `.nojekyll` stops Jekyll from processing the asset folders.
For a custom domain, add a `CNAME` file with the domain and point a DNS `CNAME`
record at `kenny-t-vo.github.io`.
