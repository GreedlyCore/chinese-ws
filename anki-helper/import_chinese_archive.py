#!/usr/bin/env python3
"""Replace existing notes' fields with HTML from numbered archive files.

Preview: python3 import_chinese_archive.py
Import:  python3 import_chinese_archive.py --apply

Each N.txt maps to deck ID N in chinese_decks.tsv. Nonempty lines must
contain front HTML | back HTML. All notes must match by deck and plain-text
front before any changes are made. Note IDs, cards, and review history stay
intact. No notes or decks are deleted or created.
"""

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import test as anki


ROOT = Path(__file__).resolve().parent


def read_archive(directory, deck_ids):
    if not directory.is_dir():
        raise ValueError(f"Archive directory not found: {directory}")
    records = {}
    files = list(directory.glob("*.txt"))
    for path in sorted(files):
        if not path.stem.isdigit() or int(path.stem) not in deck_ids:
            raise ValueError(f"Unknown deck ID in archive filename: {path.name}")
        deck_name = deck_ids[int(path.stem)]
        for number, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
            if not line.strip():
                continue
            front, separator, back = line.partition("|")
            front, back = front.strip(), back.strip()
            if not separator or not anki.plain_text(front) or not anki.plain_text(back):
                raise ValueError(f"{path}:{number}: expected nonempty front | back")
            key = (deck_name, anki.plain_text(front))
            if key in records:
                raise ValueError(f"Duplicate archive front in {deck_name}: {key[1]}")
            records[key] = (front, back)
    if not records:
        raise ValueError("Archive contains no cards.")
    return records


def make_plan(records, notes, cards_by_note, target_decks):
    existing = {}
    for note_id, note in notes.items():
        cards = cards_by_note.get(note_id, [])
        decks = {card.get("deckName") for card in cards}
        if len(decks) != 1 or not decks <= target_decks:
            raise ValueError(f"Note {note_id} has missing cards or cards in multiple/outside decks.")
        front, _, front_field, back_field = anki.extract_front_back(note)
        key = (next(iter(decks)), front)
        if key in existing:
            raise ValueError(f"Duplicate existing front in {key[0]}: {front}")
        existing[key] = (note_id, front_field, back_field)
    missing = records.keys() - existing.keys()
    extra = existing.keys() - records.keys()
    if missing or extra:
        details = ["Archive and Anki notes do not match; no changes made."]
        for label, keys in (("Archive only", missing), ("Anki only", extra)):
            for deck, front in sorted(keys):
                details.append(f"  {label}: {deck}: {front}")
        raise ValueError("\n".join(details))
    return [
        {"note_id": existing[key][0],
         "fields": {existing[key][1]: front, existing[key][2]: back}}
        for key, (front, back) in records.items()
    ]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--archive-dir", type=Path, default=ROOT / "anki_chinese_txt_archive")
    parser.add_argument("--decks-file", type=Path, default=ROOT / "chinese_decks.tsv")
    parser.add_argument("--deck", default="Chinese", help="Parent deck to replace (default: Chinese)")
    parser.add_argument("--backup-dir", type=Path, default=ROOT / "backups")
    parser.add_argument("--apply", action="store_true", help="Apply the previewed replacement")
    args = parser.parse_args()

    mapping = anki.read_deck_dictionary(args.decks_file)
    if not mapping:
        raise ValueError(f"Missing or empty deck dictionary: {args.decks_file}")
    deck_ids = {value: name for name, value in mapping.items()}
    records = read_archive(args.archive_dir, deck_ids)
    anki.invoke("version")
    target_decks = anki.descendants_of(args.deck, set(anki.invoke("deckNames")))
    if any(deck not in target_decks for deck, _ in records):
        raise ValueError("Archive contains notes outside the selected deck hierarchy.")
    cards = anki.get_cards_info(anki.invoke("findCards", query=anki.deck_search_query(args.deck)))
    note_ids = {str(card["note"]) for card in cards if card.get("deckName") in target_decks}
    notes = anki.get_notes_info(sorted(note_ids, key=int))
    if notes.keys() != note_ids:
        raise ValueError("Could not retrieve every existing note; no changes made.")
    cards_by_note = anki.cards_for_notes(notes)
    plan = make_plan(records, notes, cards_by_note, target_decks)
    print(f"Matched {len(plan)} notes across {len({deck for deck, _ in records})} decks.")
    for deck in sorted({deck for deck, _ in records}):
        print(f"  {deck}: {sum(key[0] == deck for key in records)} notes")
    if not args.apply:
        print("Preview only. Run again with --apply to replace fields with the archive HTML.")
        return

    args.backup_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    backup = args.backup_dir / f"chinese_before_archive_{timestamp}.json"
    with backup.open("x", encoding="utf-8") as handle:
        json.dump({"deck_ids": deck_ids, "notes": notes, "cards_by_note": cards_by_note},
                  handle, ensure_ascii=False, indent=2)
    print(f"Backup: {backup.resolve()}", flush=True)
    for index, item in enumerate(plan, 1):
        anki.invoke(
            "updateNoteFields",
            note={"id": int(item["note_id"]), "fields": item["fields"]},
        )
        print(f"Updated {index}/{len(plan)}: {item['note_id']}", flush=True)

    updated = anki.get_notes_info([item["note_id"] for item in plan])
    for item in plan:
        fields = updated.get(item["note_id"], {}).get("fields", {})
        if any(fields.get(name, {}).get("value") != value for name, value in item["fields"].items()):
            raise ValueError(f"Verification failed for note {item['note_id']}; backup: {backup}")
    print(f"Imported and verified {len(plan)} notes. Review history preserved.")


if __name__ == "__main__":
    try:
        main()
    except (anki.AnkiError, ValueError, OSError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        print("If an import stopped partway, completed updates remain; rerun to finish.", file=sys.stderr)
        sys.exit(1)
