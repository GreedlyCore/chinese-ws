"""Baseline-aware plans, backups, and journaled AnkiConnect writes."""

from copy import deepcopy
import base64
from datetime import datetime, timezone
from pathlib import Path
import uuid

from .anki_connect import AnkiError, deck_query, in_scope, snapshots
from .conversion import compact, note_fields
from .format import fingerprint, load_bundle, read_decks, read_json, write_json, write_rows


def stamp():
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")


def primary_deck(note):
    if not note["cards"]:
        raise ValueError("A note has no cards; it cannot be assigned to a subdeck")
    return note["cards"][0]["deck"]


def editable(nid, note, decks):
    reverse = {name: int(key) for key, name in decks.items()}
    content = compact(note["fields"])
    return {"id": nid, "deck": reverse[primary_deck(note)],
            **(content if content is not None else {"fields": note["fields"]})}


def check_scope(note, root, nid):
    if not note["cards"] or any(not in_scope(c["deck"], root) for c in note["cards"]):
        raise ValueError(f"Note {nid} has missing cards or cards outside {root}")


def export(client, directory, root, deck_map=None):
    directory = Path(directory)
    if any((directory / name).exists() for name in ("notes.jsonl", "baseline.json", "journal.json")):
        raise ValueError("Export destination already contains a bundle. Use a fresh directory to preserve edits.")
    client.call("version")
    profile = client.call("getActiveProfile")
    names = {n for n in client.call("deckNames") if in_scope(n, root)}
    if root not in names:
        raise ValueError(f"Deck {root!r} does not exist")
    map_path = directory / "decks.json"
    decks = read_decks(map_path if map_path.exists() else deck_map) if map_path.exists() or deck_map else {}
    next_id = max(map(int, decks), default=0) + 1
    for name in sorted(names, key=lambda n: (n.count("::"), n.casefold())):
        if name not in decks.values():
            decks[str(next_id)] = name
            next_id += 1
    ids = {str(n) for n in client.call("findNotes", query=deck_query(root))}
    notes = snapshots(client, ids)
    if notes.keys() != ids:
        raise AnkiError("Anki did not return every selected note")
    for nid, note in notes.items():
        check_scope(note, root, nid)
    rows = [editable(nid, notes[nid], decks) for nid in sorted(notes, key=int)]
    rows.sort(key=lambda r: (r["deck"], int(r["id"])))
    baseline = {"profile": profile, "root": root, "decks": decks, "notes": notes}
    write_json(map_path, decks)
    write_json(directory / "baseline.json", baseline)
    write_rows(directory / "notes.jsonl", rows)
    return rows


def validate_baseline(decks, rows, baseline):
    for key, name in baseline["decks"].items():
        if decks.get(key) != name:
            raise ValueError(f"Keep existing deck alias {key} = {name!r}; add a new alias to move notes")
    for row in rows:
        nid = row["id"]
        if nid.startswith("new:"):
            continue
        if nid not in baseline["notes"]:
            raise ValueError(f"Note {nid} is not in this export's baseline")
        if row.get("op") != "delete" and set(note_fields(row)) != set(baseline["notes"][nid]["fields"]):
            raise ValueError(f"Note {nid}: preserve every original field name; schema changes are unsupported")


def validate(directory):
    directory = Path(directory)
    decks, rows = load_bundle(directory)
    if (directory / "baseline.json").exists():
        validate_baseline(decks, rows, read_json(directory / "baseline.json"))
    return decks, rows


def session(client, baseline):
    client.call("version")
    if client.call("getActiveProfile") != baseline["profile"]:
        raise ValueError("Active Anki profile differs from the exported profile")
    names = set(client.call("deckNames"))
    if baseline["root"] not in names:
        raise ValueError("The exported parent deck no longer exists")
    return names


def load_state(directory):
    directory = Path(directory)
    decks, rows = load_bundle(directory)
    baseline = read_json(directory / "baseline.json")
    validate_baseline(decks, rows, baseline)
    return decks, rows, baseline


def make_plan(client, decks, rows, baseline, model=None):
    names = session(client, baseline)
    existing = [r["id"] for r in rows if not r["id"].startswith("new:")]
    live = snapshots(client, existing)
    operations, conflicts = [], []
    models, new_first_fields = {}, set()
    for row in rows:
        nid = row["id"]
        before = live.get(nid)
        base = baseline["notes"].get(nid)
        try:
            if row.get("op") == "delete":
                if before is None:
                    continue  # Explicit deletion is already satisfied.
                check_scope(before, baseline["root"], nid)
                if before != base:
                    raise ValueError("note changed in Anki since export; cannot delete it")
                operations.append({"id": nid, "kind": "delete", "before": before, "after": None})
                continue

            target = decks[str(row["deck"])]
            if target not in names or not in_scope(target, baseline["root"]):
                raise ValueError(f"target deck {target!r} must exist inside {baseline['root']}")
            fields = note_fields(row)
            if nid.startswith("new:"):
                candidates = {n["model"] for n in baseline["notes"].values() if any(c["deck"] == target for c in n["cards"])}
                if not candidates:
                    candidates = {n["model"] for n in baseline["notes"].values()}
                chosen = model or (next(iter(candidates)) if len(candidates) == 1 else None)
                if not chosen:
                    raise ValueError("cannot infer new note type; pass --model-name")
                if chosen not in models:
                    models[chosen] = client.call("modelFieldNames", modelName=chosen)
                # Audio is populated separately after creating a vocabulary note.
                if "fields" not in row and set(models[chosen]) == set(fields) | {"ChineseAudio"}:
                    fields["ChineseAudio"] = ""
                if set(fields) != set(models[chosen]):
                    raise ValueError(f"fields must exactly match {chosen!r}: {models[chosen]}")
                first = fields[models[chosen][0]]
                if not first.strip():
                    raise ValueError("new note's first field must not be empty")
                key = (chosen, first)
                if key in new_first_fields:
                    raise ValueError("duplicate new note first field for the same note type")
                new_first_fields.add(key)
                note = {"deckName": target, "modelName": chosen, "fields": fields,
                        "options": {"allowDuplicate": False}, "tags": []}
                operations.append({"id": nid, "kind": "add", "note": note, "before": None})
                continue

            if before is None:
                raise ValueError("note no longer exists in Anki")
            check_scope(before, baseline["root"], nid)
            if before["model"] != base["model"] or set(before["fields"]) != set(base["fields"]):
                raise ValueError("note type or field schema changed in Anki")
            after = deepcopy(before)
            for key, value in fields.items():
                old, current = base["fields"][key], before["fields"][key]
                if value != old:
                    if current not in (old, value):
                        raise ValueError(f"field {key!r} changed both locally and in Anki")
                    after["fields"][key] = value
            if target != primary_deck(base):
                moved = [{**c, "deck": target} for c in base["cards"]]
                if before["cards"] not in (base["cards"], moved):
                    raise ValueError("card membership or decks changed both locally and in Anki")
                after["cards"] = moved
            if after != before:
                operations.append({"id": nid, "kind": "update", "before": before, "after": after})
        except ValueError as exc:
            conflicts.append(f"{nid}: {exc}")
    additions = [op for op in operations if op["kind"] == "add"]
    if additions and not conflicts:
        accepted = client.call("canAddNotes", notes=[op["note"] for op in additions])
        if not isinstance(accepted, list) or len(accepted) != len(additions):
            raise AnkiError("Unexpected canAddNotes response")
        for op, okay in zip(additions, accepted):
            if okay is not True:
                conflicts.append(f"{op['id']}: Anki rejected this new note (possibly a duplicate)")
    # Deletes run last, after all updates and additions have been verified.
    operations.sort(key=lambda op: op["kind"] == "delete")
    return {"operations": operations, "conflicts": conflicts}


def plan(client, directory, model=None):
    decks, rows, baseline = load_state(directory)
    if (Path(directory) / "journal.json").exists():
        raise ValueError("An apply is unfinished. Rerun apply with the same input to resume it.")
    return make_plan(client, decks, rows, baseline, model)


def describe(plan):
    operations = plan["operations"]
    lines = ["Plan: " + ", ".join(f"{sum(o['kind'] == k for o in operations)} {k}" for k in ("update", "add", "delete"))]
    for op in operations:
        lines.append(f"{op['kind'].upper()} {op['id']}")
        if op["kind"] == "update":
            for key, value in op["after"]["fields"].items():
                if value != op["before"]["fields"][key]:
                    lines.append(f"  {key}: {op['before']['fields'][key]!r} → {value!r}")
            if op["before"]["cards"] != op["after"]["cards"]:
                lines.append(f"  move all generated cards → {primary_deck(op['after'])}")
        elif op["kind"] == "add":
            lines.append(f"  {op['note']['deckName']}: {op['note']['fields']!r}")
        else:
            lines.append(f"  {op['before']['fields']!r}")
    lines.extend("CONFLICT " + conflict for conflict in plan["conflicts"])
    return "\n".join(lines)


def backup(client, directory, baseline, decks, rows, operations):
    destination = Path(directory) / "backups" / stamp()
    destination.mkdir(parents=True)
    write_json(destination / "before.json", {"baseline": baseline, "decks": decks, "rows": rows, "operations": operations})
    package = (destination / "before.apkg").resolve()
    try:
        exported = client.call("exportPackage", deck=baseline["root"], path=str(package), includeSched=True)
    except AnkiError:
        # Flatpak/remote Anki may not see the helper's filesystem. Transfer the
        # backup through the media API instead of proceeding without a backup.
        exported = None
    if exported is False:
        raise AnkiError("Anki package backup failed; no notes were changed")
    if not package.is_file() or not package.stat().st_size:
        name = f"anki-helper-backup-{uuid.uuid4().hex}.apkg"
        media = client.call("getMediaDirPath")
        remote = media.rstrip("/\\") + "/" + name
        if client.call("exportPackage", deck=baseline["root"], path=remote, includeSched=True) is not True:
            raise AnkiError("Anki package backup failed; no notes were changed")
        encoded = client.call("retrieveMediaFile", filename=name)
        if not isinstance(encoded, str) or not encoded:
            raise AnkiError(f"Could not transfer backup; Anki copy remains at {remote}")
        data = base64.b64decode(encoded, validate=True)
        if not data:
            raise AnkiError("Transferred backup is empty; no notes were changed")
        temporary = package.with_suffix(".apkg.part")
        temporary.write_bytes(data)
        temporary.replace(package)
        client.call("deleteMediaFile", filename=name)
    return destination


def same_content(left, right):
    """Tags can change independently; never overwrite them during field updates."""
    if left is None or right is None:
        return left == right
    return all(left[k] == right[k] for k in ("model", "fields", "cards"))


def new_matches(note, wanted):
    return (note is not None and note["model"] == wanted["modelName"]
            and note["fields"] == wanted["fields"] and bool(note["cards"])
            and all(c["deck"] == wanted["deckName"] for c in note["cards"]))


def execute(client, op, save):
    nid = op.get("created_id", op["id"])
    if op["kind"] == "add":
        if "created_id" in op:
            current = snapshots(client, [nid]).get(nid)
            if not new_matches(current, op["note"]):
                raise ValueError(f"Created note {nid} no longer matches the journal; inspect it before resuming")
        else:
            if op.get("status") == "pending":
                raise ValueError(f"Creation of {op['id']} has an unknown outcome. Inspect Anki, then use --recover-new {op['id']}=NOTE_ID (or =absent if no note was created).")
            op["status"] = "pending"
            save()
            created = client.call("addNote", note=op["note"])
            if not isinstance(created, int) or isinstance(created, bool) or created <= 0:
                raise AnkiError(f"Unexpected addNote result for {op['id']}; inspect Anki before retrying")
            op["created_id"] = str(created)
            save()  # Persist identity before any verification or later mutation.
            current = snapshots(client, [created]).get(str(created))
            if not new_matches(current, op["note"]):
                raise AnkiError(f"Verification failed for created note {created}")
    elif op["kind"] == "delete":
        current = snapshots(client, [nid]).get(nid)
        if current is not None:
            if current != op["before"]:
                raise ValueError(f"Note {nid} changed after planning; deletion stopped")
            op["status"] = "pending"
            save()
            client.call("deleteNotes", notes=[int(nid)])
            if snapshots(client, [nid]):
                raise AnkiError(f"Deletion verification failed for {nid}")
    else:
        current = snapshots(client, [nid]).get(nid)
        before, after = op["before"], op["after"]
        if current is None or current["model"] != before["model"]:
            raise ValueError(f"Note {nid} disappeared or changed type after planning")
        # A prior attempt may have updated fields but not yet moved cards.
        if current["fields"] not in (before["fields"], after["fields"]) or current["cards"] not in (before["cards"], after["cards"]):
            raise ValueError(f"Note {nid} changed after planning; apply stopped")
        op["status"] = "pending"
        save()
        changed = {k: v for k, v in after["fields"].items() if current["fields"][k] != v}
        if changed:
            client.call("updateNoteFields", note={"id": int(nid), "fields": changed})
        if current["cards"] != after["cards"]:
            client.call("changeDeck", cards=[int(c["id"]) for c in after["cards"]], deck=primary_deck(after))
        actual = snapshots(client, [nid]).get(nid)
        if not same_content(actual, after):
            raise AnkiError(f"Verification failed for {nid}; inspect the note and backup before resuming")
    op["status"] = "done"
    save()


def recover_new(client, journal, recoveries, save):
    for recovery in recoveries:
        temp, separator, real = recovery.partition("=")
        ops = [op for op in journal["operations"] if op["id"] == temp and op["kind"] == "add"]
        if not separator or len(ops) != 1 or ops[0].get("status") != "pending" or "created_id" in ops[0]:
            raise ValueError(f"No unresolved creation matching {recovery!r}")
        op = ops[0]
        if real == "absent":
            accepted = client.call("canAddNotes", notes=[op["note"]])
            if accepted != [True]:
                raise ValueError("Anki still rejects this addition; inspect for an existing duplicate")
            op["status"] = "ready"
        elif real.isascii() and real.isdigit() and int(real) > 0:
            if not new_matches(snapshots(client, [real]).get(real), op["note"]):
                raise ValueError(f"Note {real} does not match the pending addition")
            op["created_id"] = real
        else:
            raise ValueError("Recovery requires a numeric Note ID or absent")
        save()


def finish(client, directory, journal, save):
    """Journal the final files before replacing either file, allowing crash recovery."""
    rows = journal["rows"]
    mapping = {op["id"]: op["created_id"] for op in journal["operations"] if op["kind"] == "add"}
    ids = [mapping.get(r["id"], r["id"]) for r in rows if r.get("op") != "delete"]
    live = snapshots(client, ids)
    if set(live) != set(ids):
        raise ValueError("Some retained notes disappeared before final verification")
    for op in journal["operations"]:
        if op["kind"] == "update" and not same_content(live.get(op["id"]), op["after"]):
            raise ValueError(f"Note {op['id']} changed during apply; final verification failed")
        if op["kind"] == "add" and not new_matches(live.get(op["created_id"]), op["note"]):
            raise ValueError(f"Note {op['created_id']} changed during apply; final verification failed")
    deleted_ids = [r["id"] for r in rows if r.get("op") == "delete"]
    if snapshots(client, deleted_ids):
        raise ValueError("A deleted note reappeared during apply")
    baseline = deepcopy(journal["baseline"])
    decks = journal["decks"]
    for nid, note in live.items():
        check_scope(note, baseline["root"], nid)
        if primary_deck(note) not in decks.values():
            raise ValueError(f"Add the current deck {primary_deck(note)!r} to decks.json in a fresh export")
    baseline["decks"] = decks
    # Omitted notes retain their previous baseline; omission never deletes them.
    baseline["notes"].update(live)
    for nid in deleted_ids:
        baseline["notes"].pop(nid, None)
    journal["final_baseline"] = baseline
    journal["final_rows"] = [editable(nid, live[nid], decks) for nid in ids]
    journal["status"] = "committing"
    save()
    commit(directory, journal)


def commit(directory, journal):
    directory = Path(directory)
    write_rows(directory / "notes.jsonl", journal["final_rows"])
    write_json(directory / "baseline.json", journal["final_baseline"])
    journal["status"] = "complete"
    write_json(Path(journal["backup"]) / "journal.json", journal)
    (directory / "journal.json").unlink()


def apply(client, directory, model=None, recoveries=()):
    directory = Path(directory)
    journal_path = directory / "journal.json"
    if journal_path.exists():
        journal = read_json(journal_path)
        session(client, journal["baseline"])
        if journal.get("status") == "committing":
            # Do not overwrite edits made after a crash between file replacements.
            decks, rows = load_bundle(directory)
            current_base = read_json(directory / "baseline.json")
            if decks != journal["decks"] or rows not in (journal["rows"], journal["final_rows"]) or current_base not in (journal["baseline"], journal["final_baseline"]):
                raise ValueError("Bundle changed during interrupted commit; preserve edits before recovering")
            commit(directory, journal)
            return journal
        decks, rows, baseline = load_state(directory)
        if fingerprint(decks, rows, baseline, model) != journal["fingerprint"]:
            raise ValueError("Unfinished apply: keep the same input files and --model-name when resuming")
    else:
        if recoveries:
            raise ValueError("--recover-new requires an unfinished journal")
        decks, rows, baseline = load_state(directory)
        result = make_plan(client, decks, rows, baseline, model)
        print(describe(result))
        if result["conflicts"]:
            raise ValueError("Resolve conflicts before applying; no changes made")
        operations = result["operations"]
        if not operations:
            # A no-op apply never touches Anki or rewrites the editing files.
            return {"operations": [], "status": "complete"}
        destination = backup(client, directory, baseline, decks, rows, operations)
        journal = {"fingerprint": fingerprint(decks, rows, baseline, model),
                   "baseline": baseline, "decks": decks, "rows": rows,
                   "operations": operations, "backup": str(destination.resolve()), "status": "applying"}
        write_json(journal_path, journal)
    def save():
        write_json(journal_path, journal)
    recover_new(client, journal, recoveries, save)
    for op in journal["operations"]:
        session(client, journal["baseline"])
        # Re-verify completed operations too; never silently replay a changed note.
        if op.get("status") == "done":
            nid = op.get("created_id", op["id"])
            current = snapshots(client, [nid]).get(nid)
            okay = (current is None if op["kind"] == "delete" else
                    new_matches(current, op["note"]) if op["kind"] == "add" else
                    same_content(current, op["after"]))
            if not okay:
                raise ValueError(f"Previously completed operation {op['id']} changed; inspect Anki before resuming")
            continue
        execute(client, op, save)
        print(f"Verified {op['kind']}: {op.get('created_id', op['id'])}", flush=True)
    finish(client, directory, journal, save)
    return journal
