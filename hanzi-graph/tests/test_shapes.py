import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from shape_data import character_shapes, parse_ids, read_ids


class ShapesTest(unittest.TestCase):
    def test_nested_and_invalid_ids(self):
        tree = parse_ids('⿰亻⿱一口')
        self.assertEqual(tree['children'][1]['children'][1]['part'], '口')
        for invalid in ('', '⿰亻', '⿰亻也口'):
            self.assertIsNone(parse_ids(invalid))

    def test_region_preference_and_cycle_termination(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'ids.txt'
            path.write_text('U+4ED6\t他\t⿰人也[T]\t⿰亻也[G]\nU+4E5F\t也\t也\nU+4EBB\t亻\t⿰他一\n')
            self.assertEqual(read_ids(path)['他'], '⿰亻也')
            result = character_shapes([{'id':'他'}, {'id':'?'}], path)
            self.assertLess(len(result['他']['expanded']), 20)
            self.assertEqual(result['?']['ids'], '')

    def test_collection_coverage_and_known_decompositions(self):
        script = (ROOT/'dist/data.js').read_text()
        data = json.loads(script.removeprefix('window.HANZI_DATA=').rstrip(';\n'))
        chars = [n for n in data['nodes'] if len(n['id']) == 1]
        shapes = character_shapes(chars, ROOT/'data/ids.txt')
        self.assertEqual(shapes, data['shapes'])
        self.assertTrue(all(parse_ids(s['expanded']) for s in shapes.values()))
        self.assertEqual(shapes['他']['parts'], ['亻','也'])
        self.assertEqual(shapes['她']['parts'], ['女','也'])
        self.assertEqual(shapes['地']['parts'], ['土','也'])

    def test_dictionary_coverage(self):
        script = (ROOT/'dist/data.js').read_text()
        data = json.loads(script.removeprefix('window.HANZI_DATA=').rstrip(';\n'))
        self.assertEqual(set(data['characterInfo']), set(data['shapes']))
        for c, info in data['characterInfo'].items():
            self.assertTrue(info['pinyin'], c)
            self.assertTrue(info['meaning'], c)
            self.assertTrue(info['readings'], c)
        self.assertIn('chicken', data['characterInfo']['鸡']['meaning'].lower())
        self.assertEqual(data['characterInfo']['妈']['etymology']['phonetic'], '马')
        self.assertEqual(data['characterInfo']['水']['etymology']['type'], 'pictographic')
        self.assertEqual(data['componentInfo']['亻']['pinyin'], 'rén')
        self.assertEqual(data['componentInfo']['马']['pinyin'], 'mǎ')

    def test_portable_bundle(self):
        page = (ROOT/'Hanzi-Words.html').read_text()
        self.assertIn('id="characters-tab"', page)
        self.assertIn('window.HANZI_DATA=', page)
        self.assertIn('data:text/plain;base64,', page)
        self.assertNotIn('<script defer src=', page)
        self.assertNotIn('href="IDS-LICENSE.txt"', page)


if __name__ == '__main__':
    unittest.main()
