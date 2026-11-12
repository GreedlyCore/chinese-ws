"""Rebuild data and create a portable offline HTML file. No dependencies."""
from pathlib import Path
import argparse, re
from build_data import build, refresh

ROOT = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--refresh', action='store_true', help='Capture current Chinese notes from AnkiConnect first (read only)')
args = parser.parse_args()
if args.refresh:
    refresh()
build()
dist = ROOT / 'dist'
page = (dist / 'index.html').read_text()
page = page.replace('<link rel="stylesheet" href="style.css">', '<style>' + (dist / 'style.css').read_text() + '</style>')
# Inline scripts retain document order and run once the body has been parsed.
scripts = []
def inline(match):
    source = dist / match.group(1)
    scripts.append('<script>' + source.read_text().replace('</script', '<\\/script') + '</script>')
    return ''
page = re.sub(r'<script defer src="([^"]+)"></script>', inline, page)
page = page.replace('</body>', ''.join(scripts) + '</body>')
output = ROOT / 'Hanzi-Words.html'
output.write_text(page)
print(f'Offline page: {output} ({output.stat().st_size:,} bytes)')
