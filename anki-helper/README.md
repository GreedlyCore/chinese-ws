# Anki Helper

Small tools for maintaining the `Chinese` deck in desktop Anki. They can export
cards to editable files, check your changes, apply them safely, and add Mandarin
audio.

Requires Python 3.10+, desktop Anki, and the AnkiConnect add-on. Run commands from
this folder and keep the same Anki profile open while a command is working.

## Edit cards

Export the deck into a new working directory:

```sh
python3 -m anki_helper export \
  --deck Chinese \
  --out data/chinese \
  --deck-map chinese_decks.tsv
```

Edit `data/chinese/notes.jsonl`, then validate and preview the changes before
applying them:

```sh
python3 -m anki_helper validate data/chinese
python3 -m anki_helper preview data/chinese
python3 -m anki_helper apply data/chinese
```

A new note looks like this:

```json
{"id":"new:001","deck":2,"hanzi":"东北","pinyin":"dōng běi","meaning":"Northeast","hint":"东 = east + 北 = north"}
```

Keep the IDs of exported notes. Give new notes a unique ID beginning with
`new:`. To delete a note, set `"op":"delete"`; simply removing its line does not
delete it. Separate pinyin syllables with spaces, and leave `baseline.json`
unchanged.

The `apply` command creates a backup. If it is interrupted, run the same command
again. For a new note type that cannot be detected automatically, add
`--model-name "Basic"` to `preview` and `apply`.

To create pipe-separated files for manual Anki import:

```sh
python3 -m anki_helper build-txt data/chinese
```

In Anki, choose the matching subdeck, the **Pipe** separator, and **Allow HTML**.

## Add Mandarin audio

Audio generation also requires `ffmpeg` and `ffprobe`:

```sh
uv venv .venv
uv pip install --python .venv/bin/python -r requirements-audio.txt

.venv/bin/python -m anki_helper.audio prepare data/chinese-audio --deck Chinese
.venv/bin/python -m anki_helper.audio generate data/chinese-audio
.venv/bin/python -m anki_helper.audio apply data/chinese-audio
```

`prepare` creates `plan.json`. Review it before generating audio; you can change
the text, voice, speed, or supply your own MP3 with an absolute `file` path.
Generation is resumable and caches finished clips. Applying audio backs up the
affected notes and settings while preserving card IDs, fields, tags, and review
history.

To repeat answer audio automatically, use the same plan directory:

```sh
.venv/bin/python -m anki_helper.audio playback data/chinese-audio --repeat 3
```

Use `--repeat 1` to return to click-only playback. If audio buttons are hidden,
enable **Show play buttons on cards with audio** in Anki preferences. Sync media
afterward to make the recordings available on your phone.

## Other tools

- `create_calendar_subdeck.py` prepares meals and calendar vocabulary.
- `import_chinese_archive.py` restores older numbered HTML archives.
- `prompt-to-anki-txt.md` is a template for drafting importable cards.

Run the tests with:

```sh
python3 -m unittest discover -s tests -v
```

Exports, generated audio, and backups under `data/` stay local and are excluded
from Git.
