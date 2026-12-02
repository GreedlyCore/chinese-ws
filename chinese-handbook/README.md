# Chinese Grammar Handbook

This project contains the LaTeX source and a standalone entry point. Build the rendered PDF locally; generated output is excluded from Git.

## Files

- `main.tex` — LaTeX document entry point
- `preamble.tex` — page layout, fonts, colors, tables, and callout styles
- `chapter0-intro.tex` — Chapter 0: Introduction, example markers, exception tags, and MW/Adj abbreviations
- `chapter1.tex` — Chapter 1: Phonetics
- `chapter2.tex` — Chapter 2: Sentence Construction, with review of lessons 2–6
- `chapter3.tex` — Chapter 3: Health, Campus Life, and Questions (lesson 7)
- `chapter4.tex` — Chapter 4: Introductions, Study, and Daily Routines (lesson 8)
- `chapter6.tex` — Chapter 5: Family, Work, and Age (lesson 9); stable source filename
- `chapter5.tex` — Additional Material, A: Festivals; stable source filename
- `answer-key.tex` — answers and model responses at the end of the book
- `book.py` — build both editions, serve an offline preview, or explicitly publish reviewed changes
- `handbook-textbook-prompt-txt.md` — structure and style prompt for future chapters
- `build/main.pdf` — rendered handbook
- `sources/` — page-by-page lecture and textbook transcriptions, visual OCR notes, ordered textbook photos, and vocabulary reference
- `Makefile` — rebuild commands
- `pdf.sh` — build wrapper with optional cleanup and engine selection
- `install.sh` — Ubuntu 22.04 dependency installer
- `latexmkrc` — `latexmk` configuration

## Requirements

- XeLaTeX
- Pandoc 3.x
- Noto CJK fonts (`Noto Serif CJK SC`, `Noto Sans CJK SC`, `Noto Sans Mono CJK SC`)
- DejaVu Serif for Russian pronunciation cues in Chapter 1
- LaTeX packages available through a standard TeX Live installation, including `xeCJK`, `tcolorbox`, `booktabs`, and `longtable`
- TikZ for the sentence-structure and distance diagrams (rendered directly as vector graphics)

## Build

### Build and review both editions

From the workspace root, run:

```bash
python3 chinese-handbook/book.py build
python3 chinese-handbook/book.py preview
```

The build follows the chapter order and Additional Material grouping in `main.tex`,
compiles the PDF, and assembles the complete website with working Hanzi graph links.
Source filenames and existing anchors stay stable when chapters move. Printed
chapter numbers follow book order; filenames do not determine numbering.

Review the webpage at <http://127.0.0.1:8000/handbook/> and the PDF at
<http://127.0.0.1:8000/handbook/handbook.pdf>. The files are also available at
`build/offline/handbook/index.html` and `build/main.pdf`. Use the local server for
web review so browser storage and links behave normally. Stop it with Ctrl+C;
use `preview --port 8001` to choose another port.

The command finds standard local TeX Live installations. If Pandoc is unavailable,
it can use the existing Docker image `pandoc/core:3.6`; it does not download images
or install dependencies automatically. The remaining build requirements still apply.

Builds and previews never commit, push, or publish. After **Anton has checked both
offline editions and explicitly approved the current changes**, commit only the
reviewed changes and use:

```bash
python3 chinese-handbook/book.py publish --dry-run
# Only after explicit review and publication approval:
python3 chinese-handbook/book.py publish --reviewed
```

The dry run makes no remote calls. Publication verifies the source/output hashes
from the local build, requires a clean worktree on `main`, and pushes `HEAD` to
`origin/main`. The existing GitHub Pages workflow builds and deploys both editions.
It does not stage files, create commits, or push tags. Apply the release-version
policy below when preparing a release; obtain approval before pushing its tag too.
If sources or review output change, build and review again before publishing.

### PDF-only build

On Ubuntu 22.04, install the required TeX Live packages first:

```bash
bash install.sh
```

Run from this directory:

```bash
make
```

The build runs `latexmk` with XeLaTeX and writes compiler output to `artifacts/`.
The final PDF is copied to `build/main.pdf` after a successful build.

To remove generated build files:

```bash
make clean
```

## Lecture sources and vocabulary scope

Lessons 1–8 (396 PDF pages) were extracted page by page and visually checked
against rendered slides. Chapter 4 also uses textbook lesson 8, pp. 58–68,
visually transcribed from eleven photos. Upright copies in
`sources/textbook8-pages/` restore textbook page order; originals were kept locally in `../zzz/`
and are not included in this repository. They are not needed to build the handbook. Page 58 is inferred from the facing page 59; the remaining
page numbers are visible. The Markdown transcripts in `sources/` retain page
numbers and document image-only content, diagrams, and source errors. See
[`sources/README.md`](sources/README.md) for the chapter mapping and review notes.

Chapters 1–3 use lessons 1–7 and the available Chinese Anki vocabulary.
Chapter 4 adds lesson 8 vocabulary and glosses the textbook's optional
speaking-task words. Earlier grammar is cross-referenced rather than retaught.
The textbook's final listening exercise needs a recording that was not supplied;
its missing answers are not invented.

The Anki reference uses local exports dated November 8, 2026; live collection
access was unavailable. No Anki notes, media, or scheduling data were changed.

## Chapter review sections

Grammar chapters include mixed practice and combined examples. Chapter 2 uses
eight writing/speaking tasks and seven everyday exchanges with personal follow-up
prompts, tone-colored pinyin, and English. No blank writing space is added to
the digital PDF. All exercise keys are grouped by chapter at the end of the book;
open tasks have labelled sample responses. The webpage provides locally saved
text-entry fields beneath exercises and “Your turn” prompts.

## Correct and incorrect example markers

Use `\goodexample{汉字}` (soft green + ✅) and `\badexample{汉字}`
(soft red + ❌) for examples explicitly recommended or rejected in a correction
or usage warning. These wrappers replace bold emphasis on the Chinese expression;
keep pinyin and English outside them so their existing colors remain unchanged.
Mark the complete Chinese example or just the expression under discussion.
Both superscripts are fixed 5.5 pt vector symbols raised like footnote markers,
with no emoji font requirement or added line height. They work for pairs and
standalone examples. The underlying `\correctexample` / `\incorrectexample`
commands remain available for the legend and pronunciation-only comparisons.
Use `{}` after a wrapper before a following English word to retain spacing.
A cross means unsuitable for the stated meaning or pattern; retain contextual
qualifications. Ordinary examples and neutral contrasts need no marker.
Correction exercises show crosses and their corrected answers show checks;
multiple-choice options stay unmarked so the quiz still works.
The reader legend and MW/Adj abbreviation guide appear in Chapter 0.

Lesson 9 was checked against all 41 lecture slides and the ten textbook photos (pp. 69–78). The handbook adapts the picture and role-play exercises. The paired listening activity uses the learner’s own family description. The original p. 78 listening answers require a recording that was not supplied.
