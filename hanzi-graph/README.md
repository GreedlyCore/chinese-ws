# Hanzi → Words

Open `Hanzi-Words.html` in a browser. This single file works offline and can be moved anywhere. No server or installation required. The editable version is `dist/index.html` with its adjacent assets. Plotly is bundled locally.

Use the small Night / Light button in the header to switch themes. Your choice is saved in this browser, including in the portable offline page.

Search by Hanzi, pinyin (with or without tones), or meaning; press Enter to explore the first match. In Words, **Starting deck** limits the left list. Set **Graph connections** to **Selected deck** to explore within it or **All decks** to follow connections across the published collection while keeping the left list filtered. Click graph nodes or connection buttons to explore. Scroll to see larger families, drag to pan, and use Reset view to restore the current family.

The page displays the snapshot capture time and graph counts. A refresh stores the full Anki snapshot locally in `data/private/anki-snapshot.json`, which is ignored by Git. The builder excludes notes tagged `sensitive` and the configured ban-list entries before generating the public graph. This is an offline snapshot, not a live connection or a claim about review mastery. Only notes actually present in Anki are included. Refreshing reads Anki without changing it.

In Words, characters that appear only inside a longer entry show dictionary pinyin and a short English gloss where available. Search includes these readings and glosses. The detail panel identifies their dictionary source.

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
this folder. Put one exact Hanzi entry or `deck:` rule on each line:

```text
某个词
deck:Chinese::Public-place-namedropping
deck:L2-Family
```

Deck paths are case-sensitive and may be full paths or relative to `Chinese`.
Each deck rule excludes that deck and all nested subdecks (at `::` boundaries).
Cards in other decks remain eligible, even when their note also has an excluded
card. Characters occurring only in excluded vocabulary disappear from all tabs;
characters or vocabulary also present in allowed decks remain.
Blank lines and lines starting with `#` are ignored. The file is intentionally excluded from Git; only
the rebuilt website contains the effect of the list.

After changing the banlist, run `python3 build_page.py`, commit the updated
`dist/` files and `Hanzi-Words.html`, and push. A push to `main` that changes
`hanzi-graph/dist/` automatically starts the Pages deployment.

Plotly event reference: https://plotly.com/javascript/plotlyjs-events/

## Repository and hosting

Python 3.10+ and its standard library are sufficient for rebuilding. Keep
`data/private/anki-snapshot.json` locally for offline builds and `dist/` for static hosting.
The generated pages contain the saved vocabulary snapshot; refreshing the snapshot
and rebuilding updates both versions. Review the snapshot before publishing it.

GitHub Pages should publish the contents of `dist/`, with `index.html` at the
site root. Assets use paths relative to that page. The workspace Pages workflow deploys this folder on pushes to `main` when
website files change. Enable GitHub Actions as the Pages source in the remote
repository settings; see the workspace README for the future website link.

Local tooling metadata and historical previews in `.openai/` and `backups/` are
excluded from Git; the portable page and current website remain included.

## Characters tab

Switch between **Words**, **Characters**, **Similar sound**, and **Overview** at the top of the page. Characters
includes individual characters occurring inside saved vocabulary, even without
standalone cards. Search by character, pinyin, or meaning, filter
by deck, and click a result to explore its closest matches. Results show the nearest 12 characters by default, with options for 6 or 24; zero-similarity entries and the selected character are excluded. **Explore words**
returns to that character's existing word family.

**Similar shape** ranks using `100 × (1 − Levenshtein(IDS_A, IDS_B) /
max(length(IDS_A), length(IDS_B)))`, following FASPell §2.2.1. Lengths and edits
count Unicode code points, including layout symbols. This first version uses
recursively expanded component decompositions from CJKVI/CHISE, **not the paper's
stroke-level IDS**. An IDS edit is not a count of differing strokes, and the score
is not a probability of confusion. Atomic entries remain atomic.

**Shared component** filters direct components, optionally requiring the same
position and layout. **Same structure** matches the top-level layout. These are
exact filters independent of the score. Components are not necessarily dictionary
radicals.

`data/ids.txt` is bundled for offline rebuilding. Source and processing notes are
in `data/IDS-SOURCE.md`; data copyright and GPLv2 attribution appear in the page.
Rebuild as usual with `python3 build_page.py`. Run the focused checks with
`python3 -m unittest discover -s tests -v` from this folder.


**Similar sound** is the third tab. It compares dictionary readings using initial
similarity (35%), final similarity (50%), and tone agreement (15%). Initials use
an explicit table of nearby sounds; finals use normalized spelling edit distance
after restoring pinyin contractions and glide spellings. This is a first-version
heuristic, not DIMSIM or an acoustic metric. With **Ignore tones**, the other two
terms are rescaled to sum to 100%. Polyphonic characters use their best reading
pair, which is shown on each result. Selecting another character recalculates
both shape and pronunciation neighbors relative to it.

`data/dictionary.txt` bundles Make Me a Hanzi dictionary data (Unihan/CJKlib,
LGPLv3+) to supply pinyin and translations for characters without standalone
cards. All 371 current collection characters have dictionary entries. Card text
is retained where present. See `data/DICTIONARY-COPYING.txt` for upstream terms.
Decompositions display as `⿰ = 又 + 鸟`; nested groups retain their layout symbol
and parentheses. Run the interaction checks with
`node tests/characters.test.cjs` from this folder.

The selected character has a larger component panel alongside its reading and
meaning. Parts show dictionary readings and meanings, with meaning/sound clues
only where the Make Me a Hanzi origin annotation identifies those roles.
Meaning-based explanations do not imply a sound clue. Picture-based characters
such as 水 show their origin first, with the technical IDS under **View shape
breakdown**. Shape-ranking cards show only the numeric score; the bold results
heading identifies the comparison character and ordering.

## Overview tab

Overview shows every vocabulary entry from all allowed subdecks in a scrollable
word grid that stretches almost to both edges of the viewport. Banned entries and decks are excluded by the same build rules as the
other tabs. Each word appears once; generated component characters without their
own card are omitted. The large Hanzi font stays consistent across entries (36–48px by screen size), while longer words get
wider bricks. Hover a brick or focus it with the keyboard to reveal only pinyin.

Overview shuffles automatically on each page load. The Deck menu starts with
All decks; select a subdeck to focus on its entries (including nested subdecks).
Filtering preserves the current shuffled order. Click a word once for a small ✅
in its top-right corner, again for ❌, and keep clicking to alternate. Keyboard
Enter/Space works too. Marks are saved in this browser across reloads, independently
of the deck filter; they do not change Anki.
