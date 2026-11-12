from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from anki_helper import anki_text, sync
from anki_helper.anki_connect import AnkiError
from anki_helper.conversion import compact, render
from anki_helper.format import load_bundle, read_json, read_rows, write_json, write_rows


ROOT = Path(__file__).resolve().parents[1]
NORTH = {"hanzi": "北", "pinyin": "běi", "meaning": "North"}
SOUTH = {"hanzi": "南", "pinyin": "nán", "meaning": "South"}


class FakeAnki:
    """In-memory API boundary with review state separate from edited content."""

    def __init__(self):
        self.profile = "User 1"
        self.decks = ["Chinese", "Chinese::Directions-Positions", "Chinese::Family"]
        self.models = {"Basic": ["Front", "Back"], "Rich": ["Front", "Back", "Extra"]}
        self.notes = {}
        self.cards = {}
        self.calls = []
        self.next_id = 1000
        self.backup_ok = True
        self.fail_move = False
        self.fail_after_add = False
        self.fail_add_verification = False
        self._fail_next_read = False
        self.add_initial(101, render(NORTH))
        self.add_initial(102, render(SOUTH))

    def add_initial(self, nid, fields, model="Basic", deck="Chinese::Directions-Positions", reverse=False):
        self.notes[nid] = {"noteId": nid, "modelName": model, "tags": ["keep-me"],
                           "fields": {k: {"value": v, "order": i} for i, (k, v) in enumerate(fields.items())}, "cards": []}
        for order in range(2 if reverse else 1):
            cid = nid * 10 + order
            self.notes[nid]["cards"].append(cid)
            self.cards[cid] = {"cardId": cid, "note": nid, "deckName": deck, "ord": order,
                               "interval": 42, "reps": 23, "due": 200}

    def many(self, action, parameter, ids):
        return self.call(action, **{parameter: sorted(set(map(int, ids)))}) if ids else []

    def call(self, action, **params):
        self.calls.append((action, deepcopy(params)))
        if action == "version":
            return 6
        if action == "getActiveProfile":
            return self.profile
        if action == "deckNames":
            return list(self.decks)
        if action == "findNotes":
            return [nid for nid, n in self.notes.items() if any(self.cards[c]["deckName"].startswith("Chinese") for c in n["cards"])]
        if action == "notesInfo":
            if self._fail_next_read:
                self._fail_next_read = False
                raise AnkiError("simulated verification disconnect")
            return [deepcopy(self.notes.get(nid, {})) for nid in params["notes"]]
        if action == "cardsInfo":
            return [deepcopy(self.cards[cid]) for cid in params["cards"] if cid in self.cards]
        if action == "modelFieldNames":
            return self.models[params["modelName"]]
        if action == "canAddNotes":
            return [not any(n["modelName"] == wanted["modelName"] and
                            n["fields"][self.models[n["modelName"]][0]]["value"] == wanted["fields"][self.models[n["modelName"]][0]]
                            for n in self.notes.values()) for wanted in params["notes"]]
        if action == "exportPackage":
            if self.backup_ok:
                Path(params["path"]).write_bytes(b"test package")
            return self.backup_ok
        if action == "updateNoteFields":
            note = params["note"]
            for key, value in note["fields"].items():
                self.notes[note["id"]]["fields"][key]["value"] = value
            return None
        if action == "changeDeck":
            if self.fail_move:
                self.fail_move = False
                raise AnkiError("simulated move disconnect")
            for cid in params["cards"]:
                self.cards[cid]["deckName"] = params["deck"]
            return None
        if action == "deleteNotes":
            for nid in params["notes"]:
                for cid in self.notes.pop(nid)["cards"]:
                    self.cards.pop(cid)
            return None
        if action == "addNote":
            wanted = params["note"]
            nid = self.next_id
            self.next_id += 1
            self.add_initial(nid, wanted["fields"], wanted["modelName"], wanted["deckName"])
            self.notes[nid]["tags"] = []
            if self.fail_after_add:
                self.fail_after_add = False
                raise AnkiError("lost add response")
            if self.fail_add_verification:
                self.fail_add_verification = False
                self._fail_next_read = True
            return nid
        raise AssertionError(f"Unexpected action {action}")

    def mutations(self):
        return [(a, p) for a, p in self.calls if a in {"addNote", "updateNoteFields", "changeDeck", "deleteNotes"}]


class FormatTests(unittest.TestCase):
    def test_exact_prompt_examples(self):
        examples = [line for line in (ROOT / "prompt-to-anki-txt.md").read_text().splitlines() if line.startswith("<div")]
        self.assertEqual(len(examples), 3)
        for line in examples:
            front, back = line.split(" | ")
            fields = {"Front": front, "Back": back}
            structured = compact(fields)
            self.assertIsNotNone(structured)
            self.assertEqual(render(structured), fields)

    def test_escaping_tones_and_multiline(self):
        row = {"hanzi": "字|词", "pinyin": "mā má mǎ mà ma", "meaning": 'a < b & "c" | d\nnext', "hint": "line1\nline2"}
        fields = render(row)
        for color in ("#d32f2f", "#388e3c", "#1976d2", "#7b1fa2", "#666666"):
            self.assertIn(color, fields["Back"])
        self.assertIn("&lt;", fields["Back"])
        self.assertIn("&#124;", fields["Back"])
        self.assertNotIn("\n", fields["Back"])
        self.assertEqual(compact(fields), row)

    def test_no_guessing_unknown_html_or_extra_fields(self):
        for fields in (
            {"Front": "北", "Back": "běi North"},
            {**render(NORTH), "Extra": "complete extra text"},
            {**render(NORTH), "Front": render(NORTH)["Front"] + "hidden extra"},
        ):
            self.assertIsNone(compact(fields))

    def test_wrong_tone_color_is_not_silently_recolored(self):
        fields = render(NORTH)
        fields["Back"] = fields["Back"].replace("#1976d2", "#d32f2f")
        self.assertIsNone(compact(fields))

    def test_unseparated_toned_syllables_rejected(self):
        with self.assertRaisesRegex(ValueError, "Separate pinyin"):
            render({**NORTH, "pinyin": "dōngběi"})

    def test_note_reader_rejects_ambiguous_records(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "notes.jsonl"
            cases = [
                '{"id":"1","id":"2","deck":2,"fields":{"Front":"x"}}',
                '{"id":"1","deck":2,"fields":{"Front":"x"},"meaning":"lost"}',
                '{"id":"1","deck":2,"fields":{"Front":"x"},"tags":[]}',
                '{"id":"1","deck":true,"fields":{"Front":"x"}}',
                '{"id":"new:a","op":"delete"}',
                '{"id":"1","deck":3,"fields":{"Front":"x"}}',
                '{"id":"1","op":"delete"}\n{"id":"1","op":"delete"}',
            ]
            for text in cases:
                path.write_text(text)
                with self.subTest(text=text), self.assertRaises(ValueError):
                    read_rows(path, {"2": "Chinese::Directions-Positions"})


class PipelineTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "bundle"
        self.client = FakeAnki()
        self.mapping = Path(self.temp.name) / "decks.json"
        write_json(self.mapping, {"1": "Chinese", "2": self.client.decks[1], "3": self.client.decks[2]})

    def export(self):
        return sync.export(self.client, self.path, "Chinese", self.mapping)

    def rows(self):
        return load_bundle(self.path)[1]

    def save_rows(self, rows):
        write_rows(self.path / "notes.jsonl", rows)

    def apply(self, **kwargs):
        with redirect_stdout(StringIO()):
            return sync.apply(self.client, self.path, **kwargs)

    def test_export_roundtrip_has_zero_writes(self):
        original = deepcopy(self.client.notes)
        rows = self.export()
        self.assertEqual(rows[0], {"id": "101", "deck": 2, **NORTH})
        self.assertEqual(sync.plan(self.client, self.path), {"operations": [], "conflicts": []})
        self.apply()
        self.assertEqual(self.client.notes, original)
        self.assertEqual(self.client.mutations(), [])
        self.assertFalse((self.path / "backups").exists())

    def test_raw_export_is_lossless_for_all_fields(self):
        fields = {"Front": "<ruby>学<rt>xué</rt></ruby>", "Back": '<img src="diagram.png">\n[sound:word.mp3]\t &amp;  ', "Extra": "line1\nline2"}
        self.client.add_initial(103, fields, "Rich")
        rows = self.export()
        self.assertEqual(next(r for r in rows if r["id"] == "103")["fields"], fields)
        self.apply()
        self.assertEqual(self.client.mutations(), [])

    def test_reexport_refuses_to_overwrite_edits(self):
        self.export()
        with self.assertRaisesRegex(ValueError, "fresh directory"):
            self.export()

    def test_export_reuses_legacy_dictionary(self):
        legacy = self.path.parent / "chinese_decks.tsv"
        names = self.client.decks + [f"Chinese::Extra{i}" for i in range(7)]
        legacy.write_text("".join(f"{i}\t{name}\n" for i, name in enumerate(names, 1)))
        rows = sync.export(self.client, self.path, "Chinese", legacy)
        self.assertEqual(rows[0]["deck"], 2)
        self.assertEqual(len(read_json(self.path / "decks.json")), 10)

    def test_omission_does_not_delete(self):
        rows = self.export()
        self.save_rows(rows[:1])
        self.apply()
        self.assertIn(102, self.client.notes)
        self.assertEqual(self.client.mutations(), [])

    def test_apply_add_update_move_delete_and_verify(self):
        self.export()
        self.save_rows([
            {"id": "101", "deck": 3, **NORTH, "meaning": "North; northern"},
            {"id": "102", "op": "delete"},
            {"id": "new:001", "deck": 2, "hanzi": "东", "pinyin": "dōng", "meaning": "East"},
        ])
        original_card = deepcopy(self.client.cards[1010])
        result = self.apply()
        self.assertEqual(result["status"], "complete")
        self.assertIn("North; northern", self.client.notes[101]["fields"]["Back"]["value"])
        self.assertEqual(self.client.cards[1010], {**original_card, "deckName": self.client.decks[2]})
        self.assertEqual(self.client.notes[101]["tags"], ["keep-me"])
        self.assertNotIn(102, self.client.notes)
        self.assertEqual([r["id"] for r in self.rows()], ["101", "1000"])
        self.assertFalse((self.path / "journal.json").exists())
        self.assertTrue((Path(result["backup"]) / "before.apkg").exists())
        self.assertTrue((Path(result["backup"]) / "journal.json").exists())
        mutations = len(self.client.mutations())
        self.apply()
        self.assertEqual(len(self.client.mutations()), mutations)

    def test_partial_fields_are_updated_and_tags_preserved(self):
        rows = self.export()
        rows[0]["meaning"] = "Northern direction"
        self.save_rows(rows)
        self.client.notes[101]["tags"].append("added-in-anki")
        self.apply()
        updates = [p for a, p in self.client.mutations() if a == "updateNoteFields"]
        self.assertEqual(set(updates[0]["note"]["fields"]), {"Back"})
        self.assertEqual(self.client.notes[101]["tags"], ["keep-me", "added-in-anki"])

    def test_same_field_conflict_blocks_all_mutations(self):
        rows = self.export()
        rows[0]["meaning"] = "local edit"
        rows[1]["meaning"] = "another local edit"
        self.save_rows(rows)
        self.client.notes[101]["fields"]["Back"]["value"] = "remote edit"
        result = sync.plan(self.client, self.path)
        self.assertTrue(result["conflicts"])
        self.assertEqual(self.client.mutations(), [])
        with self.assertRaisesRegex(ValueError, "Resolve conflicts"):
            self.apply()
        self.assertEqual(self.client.mutations(), [])

    def test_independent_anki_edit_is_merged(self):
        rows = self.export()
        rows[0]["meaning"] = "local back"
        self.save_rows(rows)
        self.client.notes[101]["fields"]["Front"]["value"] = "remote front"
        self.apply()
        self.assertEqual(self.client.notes[101]["fields"]["Front"]["value"], "remote front")
        self.assertIn("local back", self.client.notes[101]["fields"]["Back"]["value"])
        self.assertEqual(self.rows()[0]["fields"]["Front"], "remote front")

    def test_deletion_conflicts_on_changed_tags(self):
        self.export()
        self.save_rows([{"id": "101", "op": "delete"}])
        self.client.notes[101]["tags"].append("changed")
        self.assertTrue(sync.plan(self.client, self.path)["conflicts"])

    def test_schema_omission_rejected(self):
        self.client.add_initial(103, {"Front": "x", "Back": "y", "Extra": "do not omit"}, "Rich")
        rows = self.export()
        del rows[2]["fields"]["Extra"]
        self.save_rows(rows)
        with self.assertRaisesRegex(ValueError, "every original field"):
            sync.validate(self.path)

    def test_unknown_id_rejected(self):
        rows = self.export()
        rows[0]["id"] = "999"
        self.save_rows(rows)
        with self.assertRaisesRegex(ValueError, "not in this export"):
            sync.validate(self.path)

    def test_wrong_profile_rejected(self):
        self.export()
        self.client.profile = "Other profile"
        with self.assertRaisesRegex(ValueError, "profile differs"):
            sync.plan(self.client, self.path)

    def test_review_changes_do_not_conflict(self):
        rows = self.export()
        rows[0]["meaning"] = "updated meaning"
        self.save_rows(rows)
        self.client.cards[1010]["reps"] += 1
        self.assertFalse(sync.plan(self.client, self.path)["conflicts"])
        self.apply()
        self.assertEqual(self.client.cards[1010]["reps"], 24)

    def test_multiple_card_decks_preserved_or_explicitly_moved(self):
        self.client.add_initial(101, render(NORTH), reverse=True)
        self.client.cards[1011]["deckName"] = self.client.decks[2]
        rows = self.export()
        rows[0]["meaning"] = "edit with cards in two decks"
        self.save_rows(rows)
        self.apply()
        self.assertEqual(self.client.cards[1011]["deckName"], self.client.decks[2])
        rows = self.rows()
        rows[0]["deck"] = 3
        self.save_rows(rows)
        self.apply()
        self.assertEqual(self.client.cards[1010]["deckName"], self.client.decks[2])
        self.assertEqual(self.client.cards[1011]["deckName"], self.client.decks[2])

    def test_out_of_scope_card_blocks_deletion(self):
        self.export()
        self.save_rows([{"id": "101", "op": "delete"}])
        self.client.cards[1010]["deckName"] = "Other"
        self.assertTrue(sync.plan(self.client, self.path)["conflicts"])

    def test_backup_failure_changes_no_notes(self):
        rows = self.export()
        rows[0]["meaning"] = "edit"
        self.save_rows(rows)
        self.client.backup_ok = False
        with self.assertRaisesRegex(AnkiError, "backup failed"):
            self.apply()
        self.assertEqual(self.client.mutations(), [])

    def test_backup_transfers_when_anki_cannot_access_local_path(self):
        rows = self.export()
        rows[0]["meaning"] = "edit"
        self.save_rows(rows)
        original_call = self.client.call
        def sandboxed_call(action, **params):
            if action == "exportPackage":
                if not params["path"].startswith("/anki-private/"):
                    raise AnkiError("Anki sandbox cannot access helper directory")
                return True
            if action == "getMediaDirPath":
                return "/anki-private"
            if action == "retrieveMediaFile":
                import base64
                return base64.b64encode(b"transferred test package").decode()
            if action == "deleteMediaFile":
                return None
            return original_call(action, **params)
        with patch.object(self.client, "call", side_effect=sandboxed_call):
            result = self.apply()
        self.assertEqual((Path(result["backup"]) / "before.apkg").read_bytes(), b"transferred test package")

    def test_resume_between_field_update_and_move(self):
        rows = self.export()
        rows[0]["meaning"] = "edit"
        rows[0]["deck"] = 3
        self.save_rows(rows)
        self.client.fail_move = True
        with self.assertRaises(AnkiError):
            self.apply()
        self.assertTrue((self.path / "journal.json").exists())
        self.apply()
        self.assertEqual(sum(a == "updateNoteFields" for a, _ in self.client.mutations()), 1)
        self.assertEqual(self.client.cards[1010]["deckName"], self.client.decks[2])

    def add_new_row(self):
        rows = self.export()
        rows.append({"id": "new:001", "deck": 2, "hanzi": "东", "pinyin": "dōng", "meaning": "East"})
        self.save_rows(rows)

    def test_persisted_new_id_survives_verification_disconnect(self):
        self.add_new_row()
        self.client.fail_add_verification = True
        with self.assertRaises(AnkiError):
            self.apply()
        journal = read_json(self.path / "journal.json")
        self.assertEqual(journal["operations"][0]["created_id"], "1000")
        self.apply()
        self.assertEqual(sum(a == "addNote" for a, _ in self.client.mutations()), 1)
        self.assertEqual(self.rows()[-1]["id"], "1000")

    def test_unknown_add_outcome_requires_explicit_recovery(self):
        self.add_new_row()
        self.client.fail_after_add = True
        with self.assertRaises(AnkiError):
            self.apply()
        with self.assertRaisesRegex(ValueError, "unknown outcome"):
            self.apply()
        self.assertEqual(sum(a == "addNote" for a, _ in self.client.mutations()), 1)
        with self.assertRaisesRegex(ValueError, "does not match"):
            self.apply(recoveries=["new:001=101"])
        self.apply(recoveries=["new:001=1000"])
        self.assertEqual(self.rows()[-1]["id"], "1000")

    def test_resume_rejects_changed_editing_input(self):
        self.add_new_row()
        self.client.fail_add_verification = True
        with self.assertRaises(AnkiError):
            self.apply()
        rows = self.rows()
        rows[-1]["meaning"] = "changed after interruption"
        self.save_rows(rows)
        with self.assertRaisesRegex(ValueError, "same input"):
            self.apply()

    def test_resume_crash_between_bundle_file_replacements(self):
        rows = self.export()
        rows[0]["meaning"] = "new meaning"
        self.save_rows(rows)
        original_write = sync.write_json
        def fail_baseline(path, value):
            if Path(path) == self.path / "baseline.json":
                raise OSError("simulated disk interruption")
            original_write(path, value)
        with patch.object(sync, "write_json", side_effect=fail_baseline):
            with self.assertRaises(OSError):
                self.apply()
        self.assertEqual(read_json(self.path / "journal.json")["status"], "committing")
        self.apply()
        self.assertFalse((self.path / "journal.json").exists())
        self.assertEqual(sync.plan(self.client, self.path)["operations"], [])

    def test_build_exact_pipe_files(self):
        self.export()
        output = self.path / "generated"
        self.assertEqual(anki_text.build(self.path, output), {"2.txt": 2})
        lines = (output / "2.txt").read_text().splitlines()
        self.assertEqual(lines[0], render(NORTH)["Front"] + " | " + render(NORTH)["Back"])
        self.assertTrue(all(line.count("|") == 1 for line in lines))
        self.assertNotIn("#separator", "\n".join(lines))

    def test_build_rejects_raw_content_before_touching_output(self):
        self.export()
        output = self.path / "generated"
        anki_text.build(self.path, output)
        before = (output / "2.txt").read_bytes()
        rows = self.rows()
        rows[1] = {"id": "102", "deck": 2, "fields": {"Front": "南", "Back": "nán South"}}
        self.save_rows(rows)
        with self.assertRaisesRegex(ValueError, "No TXT files written"):
            anki_text.build(self.path, output)
        self.assertEqual((output / "2.txt").read_bytes(), before)

    def test_build_cleans_only_previously_generated_files(self):
        rows = self.export()
        output = self.path / "generated"
        anki_text.build(self.path, output)
        (output / "personal.txt").write_text("keep")
        self.save_rows([{"id": r["id"], "op": "delete"} for r in rows])
        self.assertEqual(anki_text.build(self.path, output), {})
        self.assertFalse((output / "2.txt").exists())
        self.assertEqual((output / "personal.txt").read_text(), "keep")


if __name__ == "__main__":
    unittest.main()
