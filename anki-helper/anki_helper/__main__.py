"""Run with python3 -m anki_helper --help."""

import argparse
from contextlib import contextmanager
import fcntl
from pathlib import Path
import sys

from .anki_connect import AnkiError, Client
from . import anki_text, sync


@contextmanager
def lock(directory):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    with (directory / ".anki-helper.lock").open("a") as handle:
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise ValueError(f"Another helper command is writing {directory}") from exc
        try:
            yield
        finally:
            fcntl.flock(handle, fcntl.LOCK_UN)


def parser():
    root = argparse.ArgumentParser(description="Anki → complete JSONL → edit → preview → apply, or build prompt-formatted TXT.")
    commands = root.add_subparsers(dest="command", required=True)
    export = commands.add_parser("export", help="Export all note fields and save a baseline")
    export.add_argument("--deck", default="Chinese")
    export.add_argument("--out", type=Path, default=Path("data/chinese"))
    export.add_argument("--deck-map", type=Path, help="Reuse an existing JSON or legacy TSV deck dictionary")
    export.add_argument("--url", default="http://127.0.0.1:8765")
    for command, help_text in (
        ("validate", "Validate editing data offline"),
        ("preview", "Show changes and conflicts without writing to Anki"),
        ("apply", "Back up, apply, and verify changes; resume unfinished work"),
        ("build-txt", "Generate ID.txt files following prompt-to-anki-txt.md"),
    ):
        cmd = commands.add_parser(command, aliases=["plan"] if command == "preview" else [], help=help_text)
        cmd.add_argument("directory", type=Path, nargs="?", default=Path("data/chinese"))
        if command in ("preview", "apply"):
            cmd.add_argument("--url", default="http://127.0.0.1:8765")
            cmd.add_argument("--model-name", help="Note type for new notes when it cannot be inferred")
        if command == "apply":
            cmd.add_argument("--recover-new", action="append", default=[], metavar="TEMP_ID=NOTE_ID", help="Resolve an interrupted addition after inspecting Anki; use =absent to explicitly retry")
        if command == "build-txt":
            cmd.add_argument("--out", type=Path, help="Output directory (default: DIRECTORY/generated)")
    return root


def main(argv=None):
    args = parser().parse_args(argv)
    try:
        if args.command == "export":
            with lock(args.out):
                rows = sync.export(Client(args.url), args.out, args.deck, args.deck_map)
            raw = sum("fields" in row for row in rows)
            print(f"Exported {len(rows)} notes ({raw} preserved as raw fields) to {args.out}")
        elif args.command == "validate":
            _, rows = sync.validate(args.directory)
            print(f"Valid: {len(rows)} records. No content omitted by the parser.")
        elif args.command in ("preview", "plan"):
            result = sync.plan(Client(args.url), args.directory, args.model_name)
            print(sync.describe(result))
            return 1 if result["conflicts"] else 0
        elif args.command == "apply":
            with lock(args.directory):
                result = sync.apply(Client(args.url), args.directory, args.model_name, args.recover_new)
            print(f"Apply complete: {len(result['operations'])} operations verified.")
            if result.get("backup"):
                print(f"Backup: {result['backup']}")
        else:
            output = args.out or args.directory / "generated"
            with lock(output):
                generated = anki_text.build(args.directory, output)
            for name, count in generated.items():
                print(f"{output / name}: {count} notes")
            if not generated:
                print("No retained notes to render; previous generated files cleared.")
    except (AnkiError, ValueError, OSError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
