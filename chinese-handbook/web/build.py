#!/usr/bin/env python3
"""Build the HTML edition with Pandoc installed on PATH."""
import pathlib, re, subprocess, shutil
from hashlib import sha256
root=pathlib.Path(__file__).resolve().parents[1]
out=pathlib.Path(__file__).resolve().parent/'dist'
out.mkdir(exist_ok=True)
macros=r'''\newcommand{\pysyl}[2]{\textcolor{tone#1}{#2}}
\newcommand{\tablehanzi}[1]{#1}
\newcommand{\correctexample}{\textsuperscript{\textcolor{handbookCheck}{✓}}}
\newcommand{\incorrectexample}{\textsuperscript{\textcolor{handbookCross}{×}}}
\newcommand{\goodexample}[1]{#1\correctexample}
\newcommand{\badexample}[1]{#1\incorrectexample}
\newcommand{\exceptiontag}[1]{\textcolor{handbookException}{\textbf{[E#1]}}}
\newenvironment{note}{\begin{quote}\textcolor{handbookNoteMarker}{}\par}{\end{quote}}
\newenvironment{formula}{\begin{quote}\textcolor{handbookFormulaMarker}{}\par}{\end{quote}}
\newcommand{\rucue}[1]{#1}
\newcommand{\aspirated}[1]{#1 ↑}
\newcommand{\phoneticcell}[2]{#1 (#2)}
'''
sections=[('chapter0-intro','Introduction'),('chapter1','Phonetics'),('chapter2','Sentence construction'),('chapter3','Health and campus life'),('chapter4','Introductions and routines'),('chapter5','Chinese festivals'),('chapter6','Family')]
sections = [(stem, title) for stem, title in sections if (root / (stem + ".tex")).exists()]
chapter_links = "\n        ".join(
    f'<li><a href="#{stem}">{title}</a></li>' for stem, title in sections
)
chapters = []
anchors = {}
for stem, title in sections:
    source = macros + (root / (stem + ".tex")).read_text(encoding="utf-8")
    source = re.sub(
        r'\\begin\{tikzpicture\}.*?\\end\{tikzpicture\}',
        r'\\textit{Diagram available in the PDF edition.}', source, flags=re.S,
    )
    result = subprocess.run(
        ["pandoc", "-f", "latex", "-t", "html5", "--mathjax", f"--id-prefix={stem}-",
         "--lua-filter", str(root / "web" / "handbook.lua")],
        input=source, text=True, capture_output=True, check=True,
    )
    for anchor in re.findall(r'\bid="([^"]+)"', result.stdout):
        anchors.setdefault(anchor.removeprefix(stem + "-"), []).append(anchor)
    chapters.append((stem, f"""
<section id="{stem}" class="chapter" data-chapter="{stem}.html">
  <div class="chapter-content">{result.stdout}</div>
  <details class="feedback" hidden>
    <summary class="review-count"></summary>
    <div class="reviews"></div>
  </details>
</section>"""))
    # Keep bookmarks and links in existing GitHub issues working.
    (out / (stem + ".html")).write_text(f"""<!doctype html>
<meta charset="utf-8"><title>{title} · Chinese Handbook</title>
<script>location.replace('./#{stem}' + (location.hash ? '-' + location.hash.slice(1) : ''));</script>
<a href="./#{stem}">Go to {title}</a>
""", encoding="utf-8")

def resolve_links(stem, content):
    def resolve(match):
        anchor = match[1]
        options = anchors.get(anchor.removeprefix(stem + "-"), [])
        if anchor not in options and len(options) == 1:
            return f'href="#{options[0]}"'
        return match[0]

    return re.sub(r'href="#([^"]+)"', resolve, content)


chapter_html = "".join(resolve_links(stem, content) for stem, content in chapters)
asset_versions = {
    name: sha256((root / "web" / name).read_bytes()).hexdigest()[:12]
    for name in ("style.css", "app.js")
}
(out / "index.html").write_text(f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>Chinese Grammar Handbook</title>
  <link rel="stylesheet" href="style.css?v={asset_versions['style.css']}">
  <script>try{{if(localStorage.getItem('hanzi-theme')==='dark')document.documentElement.dataset.theme='dark'}}catch(e){{}}</script>
  <script defer src="https://cdn.jsdelivr.net/npm/mathjax@3/es5/tex-mml-chtml.js"></script>
  <script defer src="app.js?v={asset_versions['app.js']}"></script>
</head>
<body>
<header><a class="brand" href="./"><span class="seal">字</span> Chinese Handbook</a>
<div class="header-actions">
  <div class="font-controls" role="group" aria-label="Handbook text size">
    <button id="font-smaller" type="button" aria-label="Decrease handbook text size" title="Decrease handbook text size">−F</button>
    <button id="font-larger" type="button" aria-label="Increase handbook text size" title="Increase handbook text size">+F</button>
  </div>
  <a href="handbook.pdf">Download PDF</a>
  <a href="../">Hanzi graph</a>
  <button id="theme" type="button">☾ Night</button>
</div></header>
<main>
  <aside>
    <nav aria-label="Chapters">
      <ul class="chapter-list">
        {chapter_links}
      </ul>
    </nav>
  </aside>
  <article>{chapter_html}</article>
</main>
<div id="selection" hidden><button id="suggest" type="button">Suggest a correction</button></div>
<dialog id="review-dialog" aria-labelledby="review-heading">
  <form id="review-form">
    <h2 id="review-heading">Suggest a correction</h2>
    <blockquote id="review-quote"></blockquote>
    <label for="review-text">Your suggestion</label>
    <textarea id="review-text" rows="5" maxlength="800" required></textarea>
    <p>GitHub will open in this tab with your draft ready to submit.</p>
    <div class="review-actions">
      <button id="cancel-review" type="button">Cancel</button>
      <button type="submit">Continue to GitHub</button>
    </div>
  </form>
</dialog>
</body></html>
""", encoding="utf-8")
for name in ("style.css", "app.js", "handbook.pdf"):
    shutil.copy(root / "web" / name, out / name)
shutil.copytree(root / "images", out / "images", dirs_exist_ok=True)
