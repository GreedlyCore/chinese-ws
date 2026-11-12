# Hanzi → Words

Open `Hanzi-Words.html` in a browser. This single file works offline and can be moved anywhere. No server or installation required. The editable version is `dist/index.html` with its adjacent assets. Plotly is bundled locally.

Use the small Night / Light button in the header to switch themes. Your choice is saved in this browser, including in the portable offline page.

Search by Hanzi, pinyin (with or without tones), or meaning; press Enter to explore the first match. Click graph nodes or connection buttons to explore. Filter by deck, scroll to explore larger families, drag to pan, and use Reset view to restore the current family. Compact cards use curved connectors anchored to their edges; related words are ordered to reduce crossings.

Data: 364 notes captured directly from Anki on 12 November 2026 (Shanghai time), including all 38 cards in `Which country are you from?` and 酒店 in `Where-is`. The graph has 576 nodes and 453 links. The saved snapshot is `data/anki-snapshot.json`; the page displays its capture time. This is an offline snapshot, not a live connection or a claim about review mastery. Only notes actually present in Anki are included. Refreshing reads Anki without changing it.

Each Hanzi-only alternative on a vocabulary card becomes a node; sentence exercises and numeric slang are excluded. Characters within vocabulary are included even when they lack standalone cards; these are marked as components. Links mean adding a prefix or suffix to form a longer entry present in the snapshot. Intermediate known words are retained; redundant direct links are removed. This describes spelling connections, not etymology, radicals, or guaranteed semantic composition. Repeated characters are handled by position. Names are included and counted with words. Card meanings/hints are retained verbatim.

With desktop Anki open and AnkiConnect enabled, refresh the collection snapshot and rebuild both versions:

```sh
python3 build_page.py --refresh
```

To rebuild offline from the saved snapshot:

```sh
python3 build_page.py
```

To hide entries from both the local and published graph, create `banlist.txt` in
this folder and put one exact Hanzi entry on each line. Blank lines and lines
starting with `#` are ignored. The file is intentionally excluded from Git; only
the rebuilt website contains the effect of the list.

After changing the banlist, run `python3 build_page.py`, commit the updated
`dist/` files and `Hanzi-Words.html`, and push. A push to `main` that changes
`hanzi-graph/dist/` automatically starts the Pages deployment.

Plotly event reference: https://plotly.com/javascript/plotlyjs-events/

## Repository and hosting

Python 3.10+ and its standard library are sufficient for rebuilding. Keep
`data/anki-snapshot.json` for offline builds and `dist/` for static hosting.
The generated pages contain the saved vocabulary snapshot; refreshing the snapshot
and rebuilding updates both versions. Review the snapshot before publishing it.

GitHub Pages should publish the contents of `dist/`, with `index.html` at the
site root. Assets use paths relative to that page. The workspace Pages workflow deploys this folder on pushes to `main` when
website files change. Enable GitHub Actions as the Pages source in the remote
repository settings; see the workspace README for the future website link.

Local tooling metadata and historical previews in `.openai/` and `backups/` are
excluded from Git; the portable page and current website remain included.
