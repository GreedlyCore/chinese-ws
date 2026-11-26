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
- `chapter5.tex` — Chapter 5: Culture page, covering six traditional Chinese festivals from a classroom slide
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

Chapters 3 and 4 retain their lesson exercises and answers and now also end
with a Practice Quiz and Combined Examples, matching Chapter 2: eight mixed
grammar questions with a compact answer table, followed by six integrated
examples with tone-colored pinyin and English translations. The examples
reuse each chapter’s vocabulary and previously taught words.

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
