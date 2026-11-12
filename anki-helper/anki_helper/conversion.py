"""Exact prompt-to-anki-txt.md layout, with conservative lossless decoding."""

import html
import re
import unicodedata


FRONT = '<div style="font-size: 42px; font-weight: bold; text-align: center;">{}</div>'
PINYIN = '<div style="font-size: 28px; font-weight: bold; text-align: center;">{}</div>'
MEANING = '<div style="font-size: 22px; text-align: center;{margin}">{text}</div>'
HINT = '<div style="font-size: 21px; color: #2e7d32; text-align: center; border-top: 1px solid #cccccc; padding-top: 8px;">💡: {}</div>'
COLORS = ("#666666", "#d32f2f", "#388e3c", "#1976d2", "#7b1fa2")
MARKS = {"\u0304": 1, "\u0301": 2, "\u030c": 3, "\u0300": 4}


def escaped(value):
    # Pipe is the import delimiter, even inside an HTML element.
    return html.escape(value, quote=False).replace("|", "&#124;").replace("\r\n", "\n").replace("\r", "\n").replace("\n", "<br>")


def syllables(pinyin):
    tokens = pinyin.split()
    if not tokens:
        raise ValueError("pinyin must contain at least one syllable")
    result = []
    for token in tokens:
        decomposed = unicodedata.normalize("NFD", token)
        if any(c.lower() not in "abcdefghijklmnopqrstuvwxyz" and c not in "\u0308\u0302" and c not in MARKS for c in decomposed):
            raise ValueError(f"Invalid pinyin syllable {token!r}; use tone marks and spaces between syllables")
        tones = [MARKS[c] for c in decomposed if c in MARKS]
        if len(tones) > 1:
            raise ValueError(f"Separate pinyin syllables with spaces: {token!r}")
        result.append((token, tones[0] if tones else 0))
    return result


def render(row):
    spans = "".join(f'<span style="color: {COLORS[tone]};">{escaped(token)}</span>'
                    for token, tone in syllables(row["pinyin"]))
    hint = row.get("hint", "")
    style = row.get("hint_style", "compound" if len(row["hanzi"]) > 1 else "single")
    margin = " margin-bottom: 8px;" if hint and style == "compound" else ""
    back = PINYIN.format(spans) + "<br>" + MEANING.format(margin=margin, text=escaped(row["meaning"]))
    if hint:
        back += "<br>" + HINT.format(escaped(hint))
    return {"Front": FRONT.format(escaped(row["hanzi"])), "Back": back}


def decoded_text(value):
    # Decode only our supported text encoding. Exact re-rendering below is the guard.
    return html.unescape(value.replace("<br>", "\n"))


def compact(fields):
    """Return structured content only if rendering it reproduces BOTH fields exactly."""
    if set(fields) != {"Front", "Back"}:
        return None
    front = re.fullmatch(re.escape(FRONT).replace(re.escape("{}"), "(.*?)"), fields["Front"], re.S)
    back = re.fullmatch(
        re.escape(PINYIN).replace(re.escape("{}"), "(.*?)")
        + r'<br><div style="font-size: 22px; text-align: center;( margin-bottom: 8px;)?">(.*?)</div>'
        + r'(?:<br>' + re.escape(HINT).replace(re.escape("{}"), "(.*?)") + r')?',
        fields["Back"], re.S,
    )
    if not front or not back:
        return None
    spans, margin, meaning, hint = back.groups()
    tokens = re.findall(r'<span style="color: #[0-9a-f]{6};">(.*?)</span>', spans, re.S)
    row = {"hanzi": decoded_text(front[1]), "pinyin": " ".join(map(html.unescape, tokens)), "meaning": decoded_text(meaning)}
    if hint is not None:
        row["hint"] = decoded_text(hint)
        default_compound = len(row["hanzi"]) > 1
        if bool(margin) != default_compound:
            row["hint_style"] = "compound" if margin else "single"
    try:
        return row if render(row) == fields else None
    except ValueError:
        return None


def note_fields(row):
    return dict(row["fields"]) if "fields" in row else render(row)
