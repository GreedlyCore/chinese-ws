import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import build_data


class BanlistTest(unittest.TestCase):
    def test_paths_and_descendant_boundaries(self):
        for rule in ('Public-place-namedropping', 'Chinese::Public-place-namedropping'):
            with self.subTest(rule=rule):
                self.assertTrue(build_data.deck_is_banned('Chinese::Public-place-namedropping', {rule}))
                self.assertTrue(build_data.deck_is_banned('Chinese::Public-place-namedropping::Nested', {rule}))
                self.assertFalse(build_data.deck_is_banned('Chinese::Public-place-namedropping-extra', {rule}))
                self.assertFalse(build_data.deck_is_banned('Chinese::Other', {rule}))
        self.assertTrue(build_data.deck_is_banned('Chinese::Other', {'Chinese'}))

    def test_offline_build_excludes_deck_only_content_and_preserves_shared_notes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/'data').mkdir()
            (root/'dist').mkdir()
            source = root/'data/anki-snapshot.json'
            banlist = root/'banlist.txt'
            banlist.write_text('\ufeff# comment\n\n你好\ndeck:Public-place-namedropping\n')
            hidden = 'Chinese::Public-place-namedropping'
            def note(word, decks):
                return dict(fields={'Front': word, 'Back': '<div>test</div><div>meaning</div>'},
                            cards=[dict(deck=d) for d in decks])
            notes = {'1': note('公园', [hidden]), '2': note('火车', [hidden+'::Nested']),
                     '3': note('银行', [hidden, 'Chinese::Allowed']),
                     '4': note('学校', [hidden+'-extra']), '5': note('你好', ['Chinese::Allowed']),
                     '6': {**note('私人', ['Chinese::Allowed']), 'tags': ['Sensitive']}}
            source.write_text(json.dumps(dict(root='Chinese', notes=notes, capturedAt='2026-11-12T00:00:00+00:00')))
            chars = set(''.join(n['fields']['Front'] for n in notes.values()))
            (root/'data/ids.txt').write_text('\n'.join(f'U+{ord(c):X}\t{c}\t{c}' for c in chars))
            (root/'data/dictionary.txt').write_text('\n'.join(json.dumps(dict(character=c,pinyin=['a'],definition='test')) for c in chars))
            with patch.multiple(build_data, ROOT=root, SOURCE=source, BANLIST=banlist):
                self.assertEqual(build_data.read_banlist(), ({'你好'}, {'Public-place-namedropping'}))
                with contextlib.redirect_stdout(io.StringIO()):
                    out = build_data.build()
            nodes = {n['id']: n for n in out['nodes']}
            self.assertEqual(set(nodes), {'银行', '银', '行', '学校', '学', '校'})
            self.assertEqual(nodes['银行']['decks'], ['Allowed'])
            self.assertEqual(nodes['银行']['noteIds'], ['3'])
            self.assertNotIn('私人', json.dumps(out, ensure_ascii=False))
            self.assertEqual(out['meta']['hiddenDeckNoteCount'], 2)
            self.assertEqual(out['meta']['hiddenDeckCardCount'], 3)
            self.assertEqual(set(out['shapes']), set('银行学校'))
            self.assertEqual(set(out['characterInfo']), set('银行学校'))
            self.assertTrue(all(e['source'] in nodes and e['target'] in nodes for e in out['edges']))

    def test_missing_file_and_empty_deck_rule(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'banlist.txt'
            with patch.object(build_data, 'BANLIST', path):
                self.assertEqual(build_data.read_banlist(), (set(), set()))
                path.write_text('deck:  \n')
                with self.assertRaises(ValueError):
                    build_data.read_banlist()
