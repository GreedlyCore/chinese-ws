# Handbook website

For normal local work, run `python3 chinese-handbook/book.py build` from the
workspace root to build both editions, then `python3 chinese-handbook/book.py preview`.
Review at <http://127.0.0.1:8000/handbook/>. Keep changes local until Anton has
reviewed both updated editions and explicitly approved publication; see the
parent README for the separate publishing command. No build or preview publishes.

Run `python3 chinese-handbook/web/build.py` from the workspace root with
Python 3, Pandoc, XeLaTeX, latexmk, the handbook fonts, and pdftocairo installed.
The build publishes the chapters listed in `main.tex`, renders the TikZ diagrams
as SVG, and generates the PDF download from the same source. GitHub Pages
publishes the result alongside the Hanzi graph at `/handbook/`.

## Handbook versions

`../version.tex` is the shared version shown on the PDF title page and the
website. A version has the form `chapter.solved`: the first number is the
latest written chapter and the second is the number of handbook issues fixed
and closed since that chapter became the current version. Version `6.0` is
the initial baseline; its count starts at zero.

For a release, update `version.tex`, commit the relevant changes, and create
an annotated Git tag with the exact version (for example, `6.1`). Push the
commit and tag. Count each fixed handbook issue once, when its fix is included
in the release. Closing or reopening issues does not automatically change the
version. When a new chapter is written, change the first number to that chapter
and reset the second number to zero. The website is built from `main`, so its
displayed version identifies the current handbook version; the Git tag pins
the exact release commit.

All chapters are on one page with links in the sidebar. Older chapter URLs
redirect to the corresponding section.
The input order and `Additional Material` grouping come from `main.tex`.
Festivals is supplementary chapter A; source filenames and anchors remain stable.
Formula text is centered in both editions.

Quiz questions, lesson exercises, and combined examples with a “Your turn”
prompt have labelled text areas for typed responses. Answers save automatically
in this browser's local storage and return after a refresh; they are not submitted
or synced between devices. Clearing a field removes its saved answer. If storage
is unavailable or full, the field shows a message asking the reader to copy their
answer before leaving. Edited prompts get separate storage keys so an old answer
is not shown under a different task. The answer-key appendix is linked in the sidebar.

Vocabulary that exists in the public graph links to the corresponding word.
Use `\graphword{词}` to link a word within an example sentence. Standalone
vocabulary entries marked with `\tablehanzi` link automatically when present.

Select text and write a correction in the handbook, then continue in the same
tab to submit the prefilled GitHub issue. Open issues whose title matches
`Handbook: <chapter filename>` highlight uniquely matching quotes in the text.
Hover over a highlight or focus it with the keyboard to read the suggestion
and jump to the start of its passage. New reports include a subsection link
and surrounding text to distinguish repeated quotes. Closed issues disappear
when the page refreshes suggestions, including when returning to the tab.
GitHub Pages carries a copy of open suggestions when the public API reaches
its rate limit. Issue changes trigger a deployment to refresh that copy.
