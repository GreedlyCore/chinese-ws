"""Build prompt-compliant, two-column pipe-separated import files."""

from pathlib import Path
import re

from .conversion import compact, note_fields
from .format import atomic_text, read_json, write_json
from .sync import validate


def build(directory, output):
    _, rows = validate(directory)
    output = Path(output)
    groups = {}
    errors = []
    for row in rows:
        if row.get("op") == "delete":
            continue
        fields = note_fields(row)
        if compact(fields) is None:
            errors.append(f"{row['id']}: raw fields do not match the prompt layout; explicitly convert all content to hanzi/pinyin/meaning/hint before building TXT")
            continue
        front, back = fields["Front"], fields["Back"]
        if any(c in front + back for c in "\r\n|"):
            errors.append(f"{row['id']}: physical newlines or unescaped pipes cannot appear inside a card")
            continue
        groups.setdefault(str(row["deck"]), []).append(f"{front} | {back}")
    if errors:
        raise ValueError("No TXT files written:\n" + "\n".join(errors))
    manifest_path = output / ".generated-files.json"
    previous = read_json(manifest_path) if manifest_path.exists() else []
    if not isinstance(previous, list) or any(not isinstance(n, str) or not re.fullmatch(r"[1-9][0-9]*\.txt", n) for n in previous):
        raise ValueError("Invalid generated-files manifest")
    generated = [f"{key}.txt" for key in sorted(groups, key=int)]
    for key, lines in groups.items():
        atomic_text(output / f"{key}.txt", "\n".join(lines) + "\n")
    for name in set(previous) - set(generated):
        (output / name).unlink(missing_ok=True)
    write_json(manifest_path, generated)
    return {name: len(groups[name[:-4]]) for name in generated}
