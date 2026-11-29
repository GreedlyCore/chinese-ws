# Handbook website

Build with Python 3 and Pandoc: `python3 chinese-handbook/web/build.py`.
GitHub Pages publishes this alongside the Hanzi graph at `/handbook/`.
The checked-in PDF is a snapshot; refresh `handbook.pdf` after rebuilding the
LaTeX PDF. Diagrams are currently provided in that PDF. The web edition is an
initial conversion and should be checked against the PDF after source edits.

All chapters are on one page with links in the sidebar. Older chapter URLs
redirect to the corresponding section.

Select text and write a correction in the handbook, then continue in the same
tab to submit the prefilled GitHub issue. Open issues whose title matches
`Handbook: <chapter filename>` highlight uniquely matching quotes in the text.
Hover over a highlight or focus it with the keyboard to read the suggestion.
Closing an issue removes its highlight. Edits or repeated passages can make a
quote impossible to locate. The page reads the first 100 open issues from
GitHub's public API.
