# updating the site

Live at <https://kenny-t-vo.github.io/>. Repo `kenny-t-vo/kenny-t-vo.github.io`;
the name is the hostname, so it cannot be renamed. Local folder
`/Users/kenny/dev/kenny-vo-website`.

Every command below is one paste. Each ends with `git pull --rebase` before the
push, so edits made on github.com do not block it. The rebase has to come after
the commit: git refuses to rebase when the working tree has uncommitted changes,
which it always does once you have edited a source file.

## the books

Re-render a PDF, commit, push. The PDF folders live in `books.local` beside this
file, which is not committed, and each command reads it first. Each command picks
the newest matching PDF in its folder by modification time, so a new export with a
new name needs no edit here: `Photography Portfolio*.pdf` in `PHOTOGRAPHY_DIR`,
`*Work Samples*.pdf` in `WORK_DIR`, `Vo_Kenny_CV_*.pdf` in `CV_DIR`.

**everything**

```
cd /Users/kenny/dev/kenny-vo-website && . ./books.local && ./build.sh "$(ls -t "$PHOTOGRAPHY_DIR"/Photography\ Portfolio*.pdf | head -1)" photography && ./build.sh "$(ls -t "$WORK_DIR"/*Work\ Samples*.pdf | head -1)" work && ./build.sh "$(ls -t "$CV_DIR"/Vo_Kenny_CV_*.pdf | head -1)" cv && git add -A && git commit -m "update books" && git pull --rebase && git push
```

**photography**

```
cd /Users/kenny/dev/kenny-vo-website && . ./books.local && ./build.sh "$(ls -t "$PHOTOGRAPHY_DIR"/Photography\ Portfolio*.pdf | head -1)" photography && git add -A && git commit -m "update photography" && git pull --rebase && git push
```

**work samples**

```
cd /Users/kenny/dev/kenny-vo-website && . ./books.local && ./build.sh "$(ls -t "$WORK_DIR"/*Work\ Samples*.pdf | head -1)" work && git add -A && git commit -m "update work samples" && git pull --rebase && git push
```

**cv**

```
cd /Users/kenny/dev/kenny-vo-website && . ./books.local && ./build.sh "$(ls -t "$CV_DIR"/Vo_Kenny_CV_*.pdf | head -1)" cv && git add -A && git commit -m "update cv" && git pull --rebase && git push
```

If a folder moves, edit its path in `books.local`. On a new machine, create that
file with four lines:

```
PHOTOGRAPHY_DIR="/folder/holding/the photography portfolio pdfs"
WORK_DIR="/folder/holding/the work samples pdfs"
CV_DIR="/folder/holding/the cv pdfs"
PHOTOBOOK_DIR="/folder/holding/the book's photographs"
```

## writing

Drop a `.md` or `.docx` in the Blog folder on mirai (`writings/src/` is a symlink to
it, so the drive has to be mounted), then:

```
cd /Users/kenny/dev/kenny-vo-website && ./writings.py && git add -A && git commit -m "new writing" && git pull --rebase && git push
```

Front matter goes at the very top of the file:

```
---
title: nothing fails loudly.
date: 2026-09-09
standfirst: one line under the title.
---
```

A filename starting with `_` is a draft and will not publish. Deleting the
source removes the published piece on the next run. Links are
`[the words](https://the-url.com)`. Footnotes are `[^1]` in the text and
`[^1]: the note` on its own line. Images go in `writings/src/images/` and are
written `![](images/name.jpg "caption")`.

## the photographed book

Its photographs are made from the folder `PHOTOBOOK_DIR` names in `books.local`:

```
cd /Users/kenny/dev/kenny-vo-website && . ./books.local && ~/.local/bin/py photobook.py "$PHOTOBOOK_DIR" writings/where-the-house-still-stands && ./writings.py && git add -A && git commit -m "update the photographed book" && git pull --rebase && git push
```

A photograph already made is skipped. After exporting one again, delete its three
files first, by the number its name starts with:

```
rm /Users/kenny/dev/kenny-vo-website/writings/where-the-house-still-stands/photos/*/46.avif
```

The text is `where-the-house-still-stands.md` in the Blog folder. While that file is a
draft or missing, `./writings.py` removes the page with its photographs, and the first
command makes them again.

## after editing css or js

Browsers cache assets for ten minutes, so a style change needs a new version
stamp or you will not see it:

```
cd /Users/kenny/dev/kenny-vo-website && n=$(($(grep -o 'v=[0-9]*' index.html | head -1 | cut -dv -f2 | tr -d '=')+1)) && grep -rlI "v=$((n-1))" . --exclude-dir=.git --exclude-dir=__pycache__ | xargs sed -i '' "s/v=$((n-1))/v=$n/g" && ./writings.py && git add -A && git commit -m "bump assets to v$n" && git pull --rebase && git push && echo "now at v$n"
```

## looking before pushing

```
cd /Users/kenny/dev/kenny-vo-website && python3 -m http.server 8765
```

Then open <http://localhost:8765>. Ctrl-C to stop.

## checking a deploy

Pages takes a minute or two, and the CDN holds HTML for ten.

```
gh api repos/kenny-t-vo/kenny-t-vo.github.io/actions/runs --jq '.workflow_runs[0] | "\(.status) \(.conclusion // "")"'
```

## when a command stops

`nothing to commit, working tree clean`: the build produced identical files. The
`&&` chain stops before the push, so an earlier local commit stays unpushed.

`your branch and 'origin/main' have diverged`: there is a commit on github.com and
a different one here. `git pull --rebase`, then `git push`.
