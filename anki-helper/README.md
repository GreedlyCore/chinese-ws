# Anki helper — quick start

Open desktop Anki with AnkiConnect enabled. Run these commands from this folder
using Python 3.10+.

```text
Anki → export → edit JSONL → validate → preview → apply → Anki
                    └────→ build-txt → one TXT per subdeck
```

```bash
# 1. Export once into a fresh folder, keeping your existing deck IDs.
python3 -m anki_helper export --deck Chinese --out data/chinese --deck-map chinese_decks.tsv

# 2. Edit data/chinese/notes.jsonl yourself or with an LLM.
# 3. Check the edits, preview changes, then apply them to Anki.
python3 -m anki_helper validate data/chinese
python3 -m anki_helper preview data/chinese
python3 -m anki_helper apply data/chinese

# Optional: generate files for manual Anki import.
python3 -m anki_helper build-txt data/chinese
```

`data/chinese/decks.json` — subdeck dictionary:

```json
{"1":"Chinese","2":"Chinese::Directions-Positions"}
```

`data/chinese/notes.jsonl` — example edit, addition, and deletion:

```jsonl
{"id":"1791989836562","deck":2,"hanzi":"北","pinyin":"běi","meaning":"North"}
{"id":"new:001","deck":2,"hanzi":"东北","pinyin":"dōng běi","meaning":"Northeast","hint":"东 = east + 北 = north"}
{"id":"1791989836563","op":"delete"}
```

Keep exported IDs when editing; use unique `new:…` IDs for additions. Changing
`deck` moves the note's cards. Removing a line does **not** delete anything;
`op: "delete"` deletes the note and all its cards. Separate pinyin syllables with spaces.

`data/chinese/generated/2.txt` — generated HTML, one card per line:

```text
<div style="font-size: 42px; font-weight: bold; text-align: center;">北</div> | <div style="font-size: 28px; font-weight: bold; text-align: center;"><span style="color: #1976d2;">běi</span></div><br><div style="font-size: 22px; text-align: center;">North</div>
```

For manual import, select the matching subdeck, **Pipe** separator, and **Allow HTML**.
Use `apply` for reliable updates/deletions; TXT contains no note IDs.

Existing nonstandard layouts export as `"fields":{"Front":"original HTML","Back":"original HTML"}`,
including any extra fields. Keep all content; TXT building rejects unsupported layouts.
Leave `baseline.json` untouched. Apply saves backups automatically; if interrupted,
rerun the same command. If new-note type inference fails, add `--model-name "Basic"`
(or your actual note type) to preview and apply.

## Mandarin audio

Install optional audio support (Python 3.10+, `ffprobe` required):

```sh
uv venv .venv
uv pip install --python .venv/bin/python -r requirements-audio.txt
.venv/bin/python -m anki_helper.audio prepare data/chinese-audio --deck Chinese
.venv/bin/python -m anki_helper.audio generate data/chinese-audio
.venv/bin/python -m anki_helper.audio apply data/chinese-audio
```

`prepare` reads the live collection and writes `plan.json`. It adds new notes to
an existing plan without changing previous voice assignments. Review this plan
before generating. It splits alternatives, expands the place-question exercise,
and maps numeric slang to spoken Chinese (666 remains 六六六). Isolated 炸 (zhá)
and 长 (cháng) use the homophones 札 and 常 as speech prompts to disambiguate
pronunciation. The displayed vocabulary stays unchanged.

The voices are randomly shuffled in equal proportions between Mainland Mandarin
Xiaoxiao (female) and Yunxi (male), with speed `-10%`. Each clip's settings are
saved, so repeated generation keeps the same voice.

To replace audio, edit a clip in `plan.json`, then run `generate` and `apply` again:

```json
{"label":"好吧","text":"好吧","voice":"zh-CN-YunxiNeural","rate":"-10%"}
```

Change `text`, `voice`, or `rate` to get a different cached recording. Increase
`revision` to request a fresh synthesis with the same settings. To supply your
own MP3, set `file` to its absolute path; it overrides synthesis, and its content
hash determines the cache key. Remove `file` to return to TTS. An empty `clips`
list removes audio from a note. Old recordings are retained for rollback; Anki's
Check Media can remove unused files later.

`apply` backs up notes, templates, deck settings, and a package including review
schedules. It uploads only the plan's media and updates the dedicated
`ChineseAudio` field, preserving Front, Back, tags, note IDs, and card membership.
It adds an optional field and answer-only template block to the involved note
types (including reverse answers); other notes sharing those types have an empty
field and show no extra content. Chinese decks receive cloned settings with
autoplay disabled so playback requires a click; other decks keep their settings.
Enable **Show play buttons on cards with audio** in Anki preferences if hidden.
Sync media to use the MP3s offline on your phone. Adding a note-type field may
cause Anki to request a full collection sync; use the desktop's updated collection
as the source after syncing other devices first.

The initial installed plan is `data/chinese-audio-20261108/plan.json`; use that
same directory for replacement runs. Generation retries temporary service errors,
validates MP3s, caches completed files, and can resume after interruption. It sends
only each speech prompt to the online TTS service. Anki must be open for prepare
and apply, but not for generation. Keep the chosen Anki profile open throughout.

### Repeat automatically when revealing an answer

```sh
.venv/bin/python -m anki_helper.audio playback data/chinese-audio-20261108 --repeat 3
```

This queues the existing answer audio three times using Anki's native audio
player. On cards with alternatives, the whole sequence plays three times.
Only the first set of replay buttons is visible. Nothing is queued on the
question side, including reverse cards. No MP3s are duplicated or regenerated.
The repeat count is stored in the plan and kept during later audio replacements.
Use `--repeat 1` to restore one visible set of buttons and click-only playback;
values 2–10 enable autoplay with that many repetitions. Only decks within the
selected root receive the cloned playback preset. Template/settings backups are
saved in `backups/playback-*/before.json`.

### Shorter gaps between repetitions

Clips can contain a `trim_silence` object, for example:

```json
"trim_silence": {"leading_ms": 80, "trailing_ms": 220, "threshold_db": -50}
```

This preserves 80 ms before speech and 220 ms after it, targeting about 300 ms
between repetitions, plus any audio player latency. Only edge silence is trimmed;
pauses inside phrases remain intact. MP3 encoding can add a little padding.
Run `generate` and `apply` after changing these settings. The generator reuses
cached original recordings without contacting TTS again, creates new filenames,
and keeps the originals for rollback. Removing `trim_silence` restores originals.
This requires `ffmpeg` as well as `ffprobe`. The currently installed plan uses
these 80/220 ms values. New clips inherit the plan's default trim settings.

## Other tools and checks

The main card workflow uses the Python standard library; optional audio dependencies
are listed in `requirements-audio.txt`.

- `create_calendar_subdeck.py` prepares the meals/calendar vocabulary. Run with `--help` for options.
- `test.py` is the legacy TSV export/import tool, despite its name; it is also imported by `import_chinese_archive.py`, which restores numbered HTML archives. These are separate from the JSONL workflow above.
- `prompt-to-anki-txt.md` contains instructions for drafting importable cards.

Run the automated tests from this folder:

```sh
python3 -m unittest discover -s tests -v
```

Personal exports, generated audio, and backups in `data/` are local files and are
not included in the repository. The dated audio-plan paths above describe the
original local setup; use your own prepared plan directory on a fresh checkout.
