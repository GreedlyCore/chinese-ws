"""Small standard-library AnkiConnect client. No collection database access."""

import json
from urllib.error import URLError
from urllib.request import Request, urlopen


class AnkiError(RuntimeError):
    pass


class Client:
    def __init__(self, url="http://127.0.0.1:8765"):
        self.url = url

    def call(self, action, **params):
        request = Request(
            self.url,
            data=json.dumps({"action": action, "version": 6, "params": params}).encode(),
            headers={"Content-Type": "application/json"},
        )
        try:
            with urlopen(request, timeout=120) as response:
                result = json.load(response)
        except (URLError, TimeoutError, OSError, ValueError) as exc:
            raise AnkiError(f"AnkiConnect {action} failed: {exc}") from exc
        if not isinstance(result, dict) or "result" not in result or result.get("error"):
            raise AnkiError(f"AnkiConnect {action}: {result!r}")
        return result["result"]

    def many(self, action, parameter, ids):
        ids = sorted({int(value) for value in ids})
        results = []
        for start in range(0, len(ids), 500):
            results.extend(self.call(action, **{parameter: ids[start:start + 500]}))
        return results


def deck_query(name):
    return 'deck:"' + name.replace("\\", "\\\\").replace('"', '\\"') + '"'


def in_scope(name, root):
    return name == root or name.startswith(root + "::")


def snapshots(client, ids):
    """Keep all fields and card membership; exclude changing review schedules."""
    notes = client.many("notesInfo", "notes", ids)
    notes = [note for note in notes if note and note.get("noteId")]
    cards = client.many("cardsInfo", "cards", [c for n in notes for c in n["cards"]])
    cards_by_id = {int(c["cardId"]): c for c in cards}
    result = {}
    for note in notes:
        members = []
        for cid in note["cards"]:
            if int(cid) not in cards_by_id:
                raise AnkiError(f"Missing card {cid} for note {note['noteId']}")
            card = cards_by_id[int(cid)]
            members.append({"id": str(cid), "deck": card["deckName"], "ord": card["ord"]})
        result[str(note["noteId"])] = {
            "model": note["modelName"],
            "fields": {k: v["value"] for k, v in sorted(
                note["fields"].items(), key=lambda pair: pair[1]["order"])},
            "tags": sorted(note.get("tags", [])),
            "cards": sorted(members, key=lambda c: (c["ord"], int(c["id"]))),
        }
    return result
