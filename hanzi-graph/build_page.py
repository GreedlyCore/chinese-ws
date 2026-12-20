"""Rebuild data and create a portable offline HTML file. No dependencies."""
from pathlib import Path
import argparse, re, base64
from build_data import build, refresh

ROOT = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description=__doc__)
mode = parser.add_mutually_exclusive_group()
mode.add_argument('--refresh', action='store_true', help='Capture current Chinese notes from AnkiConnect first (read only)')
mode.add_argument('--assets-only', action='store_true', help='Build the portable page with the existing public graph data')
args = parser.parse_args()
if args.refresh:
    refresh()
if not args.assets_only:
    build()
dist = ROOT / 'dist'
page = (dist / 'index.html').read_text()
page = page.replace('href="handbook/"', 'href="https://greedlycore.github.io/chinese-ws/handbook/"')
for license_name in ('IDS-LICENSE.txt', 'DICTIONARY-LICENSE.txt', 'DICTIONARY-GPL.txt'):
    license_data = base64.b64encode((dist/license_name).read_bytes()).decode('ascii')
    page = page.replace('href="' + license_name + '"',
                        'href="data:text/plain;base64,' + license_data + '" download="' + license_name + '"')
page = re.sub(r'<link rel="stylesheet" href="style\.css(?:\?[^"]*)?">',
              lambda _: '<style>' + (dist / 'style.css').read_text() + '</style>', page)
# Inline scripts retain document order and run once the body has been parsed.
scripts = []
def inline(match):
    source = dist / match.group(1)
    scripts.append('<script>' + source.read_text().replace('</script', '<\\/script') + '</script>')
    return ''
page = re.sub(r'<script defer src="([^"?]+)(?:\?[^"]*)?"></script>', inline, page)
page = page.replace('</body>', ''.join(scripts) + '</body>')
output = ROOT / 'Hanzi-Words.html'
output.write_text(page)
print(f'Offline page: {output} ({output.stat().st_size:,} bytes)')
