"""JSONL editing files and atomic metadata writes."""

import hashlib
import json
import os
from pathlib import Path
import re
import tempfile

from .conversion import render


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Repeated JSON key: {key}")
        result[key] = value
    return result


def loads(text):
    return json.loads(text, object_pairs_hook=unique_object)


def read_json(path):
    return loads(Path(path).read_text(encoding="utf-8-sig"))


def atomic_text(path, text):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp = tempfile.mkstemp(prefix="." + path.name, dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp, path)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)


def write_json(path, value):
    atomic_text(path, json.dumps(value, ensure_ascii=False, indent=2) + "\n")


def write_rows(path, rows):
    atomic_text(path, "".join(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n" for row in rows))


def read_decks(path):
    path = Path(path)
    if path.suffix == ".tsv":
        pairs = []
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            if line and not line.startswith("id\t"):
                parts = line.split("\t", 1)
                if len(parts) != 2:
                    raise ValueError(f"Invalid deck dictionary line: {line!r}")
                pairs.append(parts)
        decks = unique_object(pairs)
    else:
        decks = read_json(path)
    if not isinstance(decks, dict) or not decks:
        raise ValueError("Deck dictionary must be a nonempty ID → name object")
    for key, name in decks.items():
        if not re.fullmatch(r"[1-9][0-9]*", key) or not isinstance(name, str) or not name.strip() or any(c in name for c in "\r\n\t"):
            raise ValueError(f"Invalid deck entry: {key!r}: {name!r}")
    if len(set(decks.values())) != len(decks):
        raise ValueError("Deck names must be unique")
    return decks


def read_rows(path, decks):
    rows, seen = [], set()
    for line_number, line in enumerate(Path(path).read_text(encoding="utf-8-sig").splitlines(), 1):
        if not line.strip():
            continue
        try:
            row = loads(line)
            validate_row(row, decks)
            if row["id"] in seen:
                raise ValueError(f"Duplicate note ID {row['id']}")
            seen.add(row["id"])
            rows.append(row)
        except (ValueError, TypeError) as exc:
            raise ValueError(f"{path}:{line_number}: {exc}") from exc
    return rows


def validate_row(row, decks):
    if not isinstance(row, dict):
        raise ValueError("Expected a JSON object")
    nid = row.get("id")
    if not isinstance(nid, str) or not re.fullmatch(r"(?:[1-9][0-9]*|new:[A-Za-z0-9_-]+)", nid):
        raise ValueError("id must be a numeric string or new:unique-name")
    if row.get("op") == "delete":
        if set(row) != {"id", "op"} or nid.startswith("new:"):
            raise ValueError('Deletion must be {"id":"EXISTING_ID","op":"delete"}')
        return
    allowed = {"id", "deck", "fields"} if "fields" in row else {"id", "deck", "hanzi", "pinyin", "meaning", "hint", "hint_style"}
    if set(row) - allowed:
        raise ValueError(f"Unknown or mixed content keys: {sorted(set(row) - allowed)}")
    if type(row.get("deck")) is not int or str(row["deck"]) not in decks:
        raise ValueError("deck must be an integer present in decks.json")
    if "fields" in row:
        fields = row["fields"]
        if not isinstance(fields, dict) or not fields or any(not k or not isinstance(v, str) for k, v in fields.items()):
            raise ValueError("fields must contain named string values, including every existing field")
    else:
        for key in ("hanzi", "pinyin", "meaning"):
            if not isinstance(row.get(key), str) or not row[key].strip():
                raise ValueError(f"{key} must be a nonempty string")
        if "hint" in row and not isinstance(row["hint"], str):
            raise ValueError("hint must be a string")
        if row.get("hint_style", "single") not in ("single", "compound"):
            raise ValueError("hint_style must be single or compound")
        render(row)


def load_bundle(directory):
    directory = Path(directory)
    decks = read_decks(directory / "decks.json")
    return decks, read_rows(directory / "notes.jsonl", decks)


def fingerprint(decks, rows, baseline, model):
    value = json.dumps([decks, rows, baseline, model], sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(value.encode()).hexdigest()
