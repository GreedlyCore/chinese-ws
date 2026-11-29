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
`Handbook: <chapter filename>` appear below that chapter. Supported
browsers highlight uniquely matching quotes; edits, repeated text, whitespace,
and browser support can prevent highlights from appearing. Closing an issue
removes it from the open feedback list. GitHub's unauthenticated API limits and
the first 100 issues constrain this prototype.
