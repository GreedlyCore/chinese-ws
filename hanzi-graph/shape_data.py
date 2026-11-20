"""Component-level adaptation of FASPell §2.2.1 (not its stroke-level data)."""
from pathlib import Path
import re

OPERATORS = dict.fromkeys('⿰⿱⿴⿵⿶⿷⿸⿹⿺⿻', 2) | dict.fromkeys('⿲⿳', 3)


def read_ids(path):
    result = {}
    for line in Path(path).read_text().splitlines():
        if line.startswith('#'):
            continue
        fields = line.split('\t')
        if len(fields) < 3:
            continue
        variants = fields[2:]
        # Prefer mainland glyph form when explicitly tagged; otherwise untagged.
        chosen = next((v for v in variants if re.search(r'\[[^]]*G[^]]*\]', v)), variants[0])
        chosen = re.sub(r'\[[^]]*\]', '', chosen)
        if '&' not in chosen:
            result[fields[1]] = chosen
    return result


def parse_ids(text):
    chars = iter(text)
    def parse():
        token = next(chars)
        return {'part': token, 'children': [parse() for _ in range(OPERATORS.get(token, 0))]}
    try:
        tree = parse()
        if next(chars, None) is not None:
            return None
        return tree
    except StopIteration:
        return None


def character_shapes(nodes, path):
    ids = read_ids(path)
    def expand(c, seen=frozenset()):
        value = ids.get(c, c)
        if c in seen or value == c:
            return c
        return ''.join(t if t in OPERATORS else expand(t, seen | {c}) for t in value)
    out = {}
    for node in nodes:
        c = node['id']
        if len(c) != 1:
            continue
        raw = ids.get(c, '')
        tree = parse_ids(raw) if raw else None
        if tree is None:
            out[c] = {'ids': '', 'expanded': '', 'parts': [], 'structure': ''}
            continue
        parts = [child['part'] for child in tree['children'] if child['part'] not in OPERATORS]
        out[c] = dict(ids=raw, expanded=expand(c), parts=parts,
                      structure=tree['part'] if tree['children'] else '', tree=tree)
    return out
