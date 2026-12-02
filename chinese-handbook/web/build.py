#!/usr/bin/env python3
"""Build the web and PDF editions from the same LaTeX source."""
import json
import os
import pathlib
import re
import shutil
import subprocess
from html import escape
from hashlib import sha256
from tempfile import TemporaryDirectory
from urllib.parse import quote
root=pathlib.Path(__file__).resolve().parents[1]
out=pathlib.Path(__file__).resolve().parent/'dist'
out.mkdir(exist_ok=True)
macros=r'''\newcommand{\pysyl}[2]{\textcolor{tone#1}{#2}}
\newcommand{\backtoexercise}[2]{\hyperref[#1]{Back to #2}.}
\newcommand{\tablehanzi}[1]{\textcolor{handbookWord}{#1}}
\newcommand{\graphword}[1]{\textcolor{handbookWord}{#1}}
\newcommand{\correctexample}{\textsuperscript{\textcolor{handbookCheck}{✓}}}
\newcommand{\incorrectexample}{\textsuperscript{\textcolor{handbookCross}{×}}}
\newcommand{\goodexample}[1]{\textcolor{handbookCorrect}{#1}\correctexample}
\newcommand{\badexample}[1]{\textcolor{handbookIncorrect}{#1}\incorrectexample}
\newcommand{\exceptiontag}[1]{\textcolor{handbookException}{\textbf{[E#1]}}}
\newenvironment{note}{\begin{quote}\textcolor{handbookNoteMarker}{}\par}{\end{quote}}
\newenvironment{formula}{\begin{quote}\textcolor{handbookFormulaMarker}{}\par}{\end{quote}}
\newcommand{\rucue}[1]{#1}
\newcommand{\aspirated}[1]{#1 ↑}
\newcommand{\phoneticcell}[2]{#1 (#2)}
'''

diagram_pattern = re.compile(r'\\begin\{tikzpicture\}.*?\\end\{tikzpicture\}', re.S)
diagram_descriptions = {
    "chapter3": [
        "In 我身体很好, 我 is the main subject and 身体很好 is the whole predicate.",
        "The distance from 我的宿舍 (my dorm) to 教室 (the classroom), expressed with 离.",
    ],
    "chapter4": ["Go to the library (去图书馆) with the purpose of studying (学习)."],
    "chapter5": ["A lunar month lasts 29 or 30 days, with a full moon around day 15."],
}

def phonetics_tables(source):
    """Convert the source's phonetic grids without treating shortstack line breaks as table rows."""
    tables = []

    def argument(text, pos):
        if pos >= len(text) or text[pos] != "{":
            raise ValueError("Expected a braced phonetics argument")
        start, depth = pos + 1, 1
        for pos in range(start, len(text)):
            if text[pos] == "{":
                depth += 1
            elif text[pos] == "}":
                depth -= 1
                if depth == 0:
                    return text[start:pos], pos + 1
        raise ValueError("Unclosed phonetics argument")

    def render_cell(value):
        value = value.strip()
        if not value:
            return "<td></td>"
        if not value.startswith(r"\phoneticcell"):
            raise ValueError(f"Unexpected phonetics cell: {value!r}")
        pos = len(r"\phoneticcell")
        phonetic, pos = argument(value, pos)
        cue, pos = argument(value, pos)
        if value[pos:].strip():
            raise ValueError(f"Unexpected text after phonetics cell: {value[pos:]!r}")

        def display(text):
            text = re.sub(r"\\aspirated\{([^{}]+)\}", r"\1↑", text)
            text = re.sub(r"\\shortstack\{([^{}]+)\}", r"\1", text)
            return "<br>".join(escape(part) for part in text.split(r"\\"))

        return ('<td><div class="phonetic-cell">'
                f'<span class="phonetic-cue" lang="ru">{display(cue)}</span>'
                f'<span class="phonetic-sound">{display(phonetic)}</span>'
                '</div></td>')

    def replace(match):
        columns = int(match[1])
        content = re.sub(r"\\hline\b", "", match[2])
        rows, cells, start, depth = [], [], 0, 0
        i = 0
        while i < len(content):
            if content[i] == "{":
                depth += 1
            elif content[i] == "}":
                depth -= 1
            elif depth == 0 and content[i] == "&":
                cells.append(content[start:i])
                start = i + 1
            elif depth == 0 and content[i:i + 2] == r"\\":
                cells.append(content[start:i])
                if len(cells) != columns:
                    raise ValueError(f"Phonetics table expected {columns} columns, got {len(cells)}")
                rows.append(cells)
                cells, start = [], i + 2
                i += 1
            i += 1
        if content[start:].strip() or cells:
            raise ValueError("Incomplete phonetics table")
        label = "Mandarin finals" if columns == 9 else "Mandarin initials"
        body = "".join("<tr>" + "".join(render_cell(cell) for cell in row) + "</tr>" for row in rows)
        tables.append(f'<div class="phonetic-table-wrap"><table class="phonetic-table" aria-label="{label}"><tbody>{body}</tbody></table></div>')
        return f"\n\nHANDBOOKPHONETICSTABLE{len(tables)}END\n\n"

    pattern = re.compile(
        r"\\begin\{tabularx\}\{\\linewidth\}\{\|\*\{([89])\}\{>\{\\centering\\arraybackslash\}X\|\}\}"
        r"(.*?)\\end\{tabularx\}", re.S,
    )
    source = pattern.sub(replace, source)
    return source, tables


def embed_diagrams(stem, source, diagrams):
    def replace(match):
        number = len(diagrams) + 1
        diagrams.append(match[0])
        desc = next(descriptions, "Diagram from the Chinese Grammar Handbook")
        return rf"\includegraphics[alt={{{desc}}}]{{diagrams/diagram-{number}.svg}}"

    descriptions = iter(diagram_descriptions.get(stem, []))
    return diagram_pattern.sub(replace, source)


def build_diagrams(diagrams):
    if not diagrams:
        return
    destination = out / "diagrams"
    destination.mkdir(exist_ok=True)
    with TemporaryDirectory() as folder:
        tex = pathlib.Path(folder) / "diagrams.tex"
        tex.write_text(
            "\\documentclass[border=6pt,multi=tikzpicture]{standalone}\n"
            "\\input{preamble.tex}\n\\begin{document}\n"
            + "\n".join(diagrams) + "\n\\end{document}\n", encoding="utf-8",
        )
        subprocess.run(
            ["xelatex", "-halt-on-error", "-interaction=nonstopmode",
             f"-output-directory={folder}", str(tex)],
            cwd=root, check=True,
        )
        for page in range(1, len(diagrams) + 1):
            subprocess.run(
                ["pdftocairo", "-svg", "-f", str(page), "-l", str(page),
                 str(tex.with_suffix(".pdf")), str(destination / f"diagram-{page}.svg")],
                check=True,
            )


graph_source = (root.parent / "hanzi-graph" / "dist" / "data.js").read_text(encoding="utf-8")
graph_data = json.loads(graph_source.strip().removeprefix("window.HANZI_DATA=").removesuffix(";"))
graph_words = "\n".join(
    f"{node['id']}\t{quote(node['id'])}"
    for node in graph_data["nodes"] if not node["component"]
)
pandoc_env = {**os.environ, "HANDBOOK_GRAPH_WORDS": graph_words}
chapter_titles = {
    "chapter0-intro": "Introduction",
    "chapter1": "Phonetics",
    "chapter2": "Sentence construction",
    "chapter3": "Health and campus life",
    "chapter4": "Introductions and routines",
    "chapter5": "Festivals",
    "chapter6": "Family",
    "answer-key": "Answer key",
}
version_source = (root / "version.tex").read_text(encoding="utf-8")
version_match = re.search(r"\\newcommand\{\\handbookversion\}\{([0-9]+\.[0-9]+)\}", version_source)
if not version_match:
    raise ValueError("Invalid handbook version in version.tex")
version = version_match.group(1)
main_source = (root / "main.tex").read_text(encoding="utf-8")
sections = []
section_groups = {}
section_numbers = {}
appendix_letters = {}
group = None
appendices = False
main_number = -1
appendix_number = 0
structure = re.compile(r'\\part\*\{([^{}]+)\}|\\appendix\b|\\input\{([^}/]+)\.tex\}')
for token in structure.finditer(main_source.split(r'\begin{document}', 1)[1]):
    if token[1]:
        group = token[1]
    elif token[0] == r'\appendix':
        appendices = True
    else:
        stem = token[2]
        if stem == 'answer-key':
            section_groups[stem] = None
        else:
            section_groups[stem] = group
            if appendices:
                if appendix_number >= 26:
                    raise ValueError('More than 26 supplementary chapters are not supported')
                appendix_letters[stem] = chr(ord('A') + appendix_number)
                appendix_number += 1
            else:
                main_number += 1
                section_numbers[stem] = main_number
        chapter_source = (root / f'{stem}.tex').read_text(encoding='utf-8')
        heading = re.search(r'\\section\*?\{([^{}]+)\}', chapter_source)
        title = chapter_titles.get(stem, heading[1] if heading else stem.replace('-', ' ').title())
        sections.append((stem, title))

navigation = []
previous_group = None
for stem, title in sections:
    group = section_groups[stem]
    if group != previous_group:
        if previous_group:
            navigation.append('</ul></li>')
        if group:
            navigation.append(f'<li class="supplementary-group"><span>{escape(group)}</span><ul>')
        previous_group = group
    navigation.append(f'<li><a href="#{stem}">{escape(title)}</a></li>')
if previous_group:
    navigation.append('</ul></li>')
chapter_links = '\n'.join(navigation)
chapters = []
anchors = {}
diagrams = []
for stem, title in sections:
    source = macros + embed_diagrams(stem, (root / (stem + ".tex")).read_text(encoding="utf-8"), diagrams)
    # Page numbers and notebook instructions belong to the PDF edition.
    source = source.replace(
        "Write your answers in a notebook or a separate document, then practise saying them aloud.",
        "Type your answers below, then practise saying them aloud.",
    )
    source = re.sub(r"in the answer key on page~\\pageref\{([^}]+)\}",
                    r"in \\hyperref[\1]{the answer key}", source)
    source = re.sub(r"page~\\pageref\{([^}]+)\}", r"\\hyperref[\1]{the answer key}", source)
    source, phonetics = phonetics_tables(source)
    numbering = (["--number-sections", f"--number-offset={section_numbers[stem] - 1}"]
                 if stem in section_numbers else [])
    result = subprocess.run(
        ["pandoc", "-f", "latex", "-t", "html5", "--mathml", *numbering,
         f"--metadata=handbook-appendix:{appendix_letters.get(stem, '')}",
         f"--id-prefix={stem}-",
         "--lua-filter", str(root / "web" / "handbook.lua")],
        input=source, text=True, stdout=subprocess.PIPE, check=True,
        env={**pandoc_env, 'HANDBOOK_APPENDIX': appendix_letters.get(stem, '')},
    )
    chapter_body = result.stdout
    for number, table in enumerate(phonetics, 1):
        marker = f"<p>HANDBOOKPHONETICSTABLE{number}END</p>"
        if marker not in chapter_body:
            raise ValueError("Phonetics table marker was not preserved")
        chapter_body = chapter_body.replace(marker, table, 1)
    for anchor in re.findall(r'\bid="([^"]+)"', chapter_body):
        anchors.setdefault(anchor.removeprefix(stem + "-"), []).append(anchor)
    chapters.append((stem, f"""
<section id="{stem}" class="chapter" data-chapter="{stem}.html">
  <div class="chapter-content">{chapter_body}</div>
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


body_parts = []
previous_group = None
for stem, content in chapters:
    group = section_groups[stem]
    if group != previous_group:
        if previous_group:
            body_parts.append('</section>')
        if group:
            body_parts.append(f'<section class="book-part" aria-label="{escape(group)}"><h1>{escape(group)}</h1>')
        previous_group = group
    body_parts.append(resolve_links(stem, content))
if previous_group:
    body_parts.append('</section>')
chapter_html = ''.join(body_parts)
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
  <script defer src="app.js?v={asset_versions['app.js']}"></script>
</head>
<body>
<header><a class="brand" href="./"><span class="seal">字</span> Chinese Handbook</a>
<div class="header-actions">
  <span class="handbook-version">Version {version}</span>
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
  <div class="suggestion-column">
    <div id="suggestion-popup" role="region" aria-label="Passage suggestions" hidden></div>
  </div>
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
for name in ("style.css", "app.js"):
    shutil.copy(root / "web" / name, out / name)
shutil.copytree(root / "images", out / "images", dirs_exist_ok=True)
build_diagrams(diagrams)
subprocess.run(["make", "pdf", "SOURCE=main", "TARGET=main", "BACKEND=-xelatex"], cwd=root, check=True)
shutil.copy(root / "build" / "main.pdf", out / "handbook.pdf")
