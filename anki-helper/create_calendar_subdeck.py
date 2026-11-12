"""Prepare the meals/calendar subdeck offline, or apply against a fresh live export."""

import argparse
from copy import deepcopy
import html
from pathlib import Path
import re

from anki_helper import sync
from anki_helper.anki_connect import Client
from anki_helper.format import read_json, write_json, write_rows


HERE = Path(__file__).resolve().parent
TARGET = "Chinese::Meals-Calendar"
SEASONS = {"春", "夏", "秋", "冬", "春天", "夏天", "秋天", "冬天"}
CONTENT = [
    ("早饭", "zǎo fàn", "Breakfast", "早 = early + 饭 = meal. Also called 早餐 (zǎo cān)."),
    ("午饭", "wǔ fàn", "Lunch", "午 = noon + 饭 = meal. Also called 午餐 (wǔ cān)."),
    ("晚饭", "wǎn fàn", "Dinner; evening meal", "晚 = evening + 饭 = meal. Also called 晚餐 (wǎn cān)."),
]
NUMBERS = [("一", "yī"), ("二", "èr"), ("三", "sān"), ("四", "sì"),
           ("五", "wǔ"), ("六", "liù"), ("七", "qī"), ("八", "bā"),
           ("九", "jiǔ"), ("十", "shí"), ("十一", "shí yī"), ("十二", "shí èr")]
MONTHS = "January February March April May June July August September October November December".split()
CONTENT += [(number + "月", pinyin + " yuè", month,
             "Month names = number + 月 (month).")
            for (number, pinyin), month in zip(NUMBERS, MONTHS)]
CONTENT += [("星期" + number, "xīng qī " + pinyin, day,
             "星期 = week; Monday–Saturday use numbers 1–6.")
            for (number, pinyin), day in zip(NUMBERS[:6],
                "Monday Tuesday Wednesday Thursday Friday Saturday".split())]
CONTENT += [("星期日", "xīng qī rì", "Sunday",
             "Also called 星期天 (xīng qī tiān); both mean Sunday.")]


def plain(front):
    return html.unescape(re.sub(r"<[^>]+>", "", front)).strip()


def prepare(baseline, directory):
    decks = dict(baseline["decks"])
    alias = next((int(k) for k, v in decks.items() if v == TARGET), None)
    if alias is None:
        alias = max(map(int, decks)) + 1
        decks[str(alias)] = TARGET
    indexed = {}
    for nid, note in baseline["notes"].items():
        indexed.setdefault(plain(note["fields"].get("Front", "")), []).append((nid, note))
    rows = []
    found_seasons = set()
    for word in sorted(SEASONS):
        matches = indexed.get(word, [])
        for nid, note in matches:
            if all(c["deck"] in ("Chinese::Weather-Sky", TARGET) for c in note["cards"]):
                row = sync.editable(nid, note, baseline["decks"])
                row["deck"] = alias
                rows.append(row)
                found_seasons.add(word[0])
    if found_seasons != set("春夏秋冬"):
        raise ValueError("Could not find all four seasons in Weather-Sky or Meals-Calendar")
    for index, (hanzi, pinyin, meaning, hint) in enumerate(CONTENT, 1):
        matches = indexed.get(hanzi, [])
        if len(matches) > 1:
            raise ValueError(f"Multiple existing notes for {hanzi}; resolve duplicates first")
        if matches:
            nid, note = matches[0]
            row = sync.editable(nid, note, baseline["decks"])
            row["deck"] = alias
        else:
            row = {"id": f"new:calendar-{index:02}", "deck": alias,
                   "hanzi": hanzi, "pinyin": pinyin, "meaning": meaning, "hint": hint}
        rows.append(row)
    write_json(directory / "baseline.json", deepcopy(baseline))
    write_json(directory / "decks.json", decks)
    write_rows(directory / "notes.jsonl", rows)
    sync.validate(directory)
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="Read current Anki state, back up and apply")
    args = parser.parse_args()
    if not args.apply:
        directory = HERE / "data/chinese-meals-calendar-20261109"
        if (directory / "journal.json").exists():
            raise ValueError("An apply is unfinished; do not overwrite its bundle")
        baseline = read_json(HERE / "data/chinese-seasons-20261108/baseline.json")
        rows = prepare(baseline, directory)
        print(f"Prepared {len(rows)} notes in {directory}; live Anki unchanged")
        return
    client = Client()
    live_root = HERE / "data/chinese-meals-calendar-live-20261109"
    active_path = HERE / "data/chinese-meals-calendar-active.json"
    directory = Path(read_json(active_path)["directory"]) if active_path.exists() else live_root
    if (directory / "journal.json").exists():
        result = sync.apply(client, directory, "Basic")
    else:
        # Export anew on every completed run; existing vocabulary is reused.
        directory = live_root / sync.stamp()
        sync.export(client, directory, "Chinese")
        baseline = read_json(directory / "baseline.json")
        prepare(baseline, directory)
        client.call("createDeck", deck=TARGET)
        # Keep the interrupted run discoverable for safe journal recovery.
        write_json(active_path, {"directory": str(directory)})
        result = sync.apply(client, directory, "Basic")
    print(f"Verified {len(result['operations'])} operations in {TARGET}")
    print(f"Bundle and backup: {directory}")


if __name__ == "__main__":
    main()
