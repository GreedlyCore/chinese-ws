#!/usr/bin/env python3
"""Build the HTML edition with Pandoc installed on PATH."""
import pathlib, subprocess, shutil
root=pathlib.Path(__file__).resolve().parents[1]
out=pathlib.Path(__file__).resolve().parent/'dist'
out.mkdir(exist_ok=True)
macros=r'''\newcommand{\pysyl}[2]{#2}
\newcommand{\tablehanzi}[1]{#1}
\newcommand{\goodexample}[1]{#1}
\newcommand{\badexample}[1]{#1}
\newcommand{\exceptiontag}[1]{[E#1]}
\newcommand{\rucue}[1]{#1}
\newcommand{\aspirated}[1]{#1 ↑}
\newcommand{\phoneticcell}[2]{#1 (#2)}
'''
sections=[('chapter0-intro','Introduction'),('chapter1','Phonetics'),('chapter2','Sentence construction'),('chapter3','Health and campus life'),('chapter4','Introductions and routines'),('chapter5','Chinese festivals'),('chapter6','Family')]
for stem,title in sections:
 source=root/(stem+'.tex')
 if not source.exists(): continue
 text=macros+source.read_text()
 text=__import__('re').sub(r'\\begin\{tikzpicture\}.*?\\end\{tikzpicture\}',r'\\textit{Diagram available in the PDF edition.}',text,flags=__import__('re').S)
 result=subprocess.run(['pandoc','-f','latex','-t','html5','--mathjax'],input=text,text=True,capture_output=True,check=True)
 nav=''.join(f'<a href="{name}.html">{label}</a>' for name,label in sections if (root/(name+'.tex')).exists())
 html='''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'''+title+''' · Chinese Handbook</title><link rel="stylesheet" href="style.css"><script>try{if(localStorage.getItem('hanzi-theme')==='dark')document.documentElement.dataset.theme='dark'}catch(e){}</script><script defer src="https://cdn.jsdelivr.net/npm/mathjax@3/es5/tex-mml-chtml.js"></script><script defer src="app.js"></script></head><body><header><a class="brand" href="../"><span class="seal">字</span> Chinese Handbook</a><button id="theme">☾ Night</button></header><main><aside><a href="index.html">Handbook home</a>'''+nav+'''<a href="handbook.pdf">Download PDF</a><a href="../">Hanzi graph</a></aside><article><div class="eyebrow">CHINESE GRAMMAR HANDBOOK</div><div class="notice">Select text and choose “Suggest a correction” to share feedback with other readers.</div><div id="content">'''+result.stdout+'''</div><section class="feedback"><h2>Reader feedback</h2><p>Open suggestions for this chapter appear here. Select text to add one.</p><div id="reviews">Loading feedback…</div></section></article></main><div id="selection" hidden><button id="suggest">Suggest a correction</button></div></body></html>'''
 (out/(stem+'.html')).write_text(html)
(out/'index.html').write_text((out/'chapter0-intro.html').read_text().replace('chapter0-intro.html', 'index.html'))
for f in ['style.css','app.js']: shutil.copy(root/'web'/f,out/f)
if (root/'web/handbook.pdf').exists(): shutil.copy(root/'web/handbook.pdf',out/'handbook.pdf')
shutil.copytree(root/'images',out/'images',dirs_exist_ok=True)
