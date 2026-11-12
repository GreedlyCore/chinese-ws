from pathlib import Path
import tempfile
import unittest

from anki_helper.audio import audio_key, speech_parts, sound_field, TEMPLATE, prepare, apply, playback_template, END_MARKER, trim_bounds
from anki_helper.format import read_json, write_json
from anki_helper import sync
from test_pipeline import FakeAnki, NORTH

class AudioTests(unittest.TestCase):
    def test_trim_only_edges_and_preserve_internal_pause(self):
        log='silence_start: 0\nsilence_end: 0.3\nsilence_start: 0.8\nsilence_end: 1.0\nsilence_start: 1.7\nsilence_end: 3.0'
        start,end=trim_bounds(log,3.0,80,220)
        self.assertAlmostEqual(start,.22)
        self.assertAlmostEqual(end,1.92)
        self.assertEqual(trim_bounds('',3,80,220),(0,3))
        with self.assertRaises(ValueError):
            trim_bounds('silence_start: 0\nsilence_end: 3.0',3,80,220)

    def test_trim_settings_invalidate_cache(self):
        original=dict(text='好吧',voice='zh-CN-YunxiNeural',rate='-10%')
        trimmed=dict(original,trim_silence=dict(leading_ms=80,trailing_ms=220,threshold_db=-50))
        self.assertNotEqual(audio_key(original),audio_key(trimmed))
    def test_repeat_template_preserves_content_and_is_replaceable(self):
        original='{{FrontSide}}<hr id=answer>{{Back}}'+TEMPLATE
        triple=playback_template(original,3)
        self.assertEqual(triple.count('{{ChineseAudio}}'),3)
        self.assertEqual(triple.count('display:none'),1)
        self.assertTrue(triple.startswith('{{FrontSide}}<hr id=answer>{{Back}}'))
        self.assertEqual(playback_template(triple,3),triple)
        single=playback_template(triple,1)
        self.assertEqual(single.count('{{ChineseAudio}}'),1)
        self.assertNotIn('display:none',single)
        self.assertEqual(single.count(END_MARKER),1)

    def test_alternatives_and_html(self):
        self.assertEqual(speech_parts('<div>不知道 / 不知</div>'), [('不知道','不知道'),('不知','不知')])
        self.assertEqual(speech_parts('<div>好吧<br>好的</div>'), [('好吧','好吧'),('好的','好的')])

    def test_slang_and_optional_word(self):
        self.assertEqual(speech_parts('520'), [('520','我爱你')])
        self.assertEqual(speech_parts('没（有）'), [('没','没'),('没有','没有')])

    def test_sentence_expansion(self):
        self.assertEqual(speech_parts('请问，{银行 / 医院}在哪儿？ 你去哪儿？'),
                         [('请问，银行在哪儿？','请问，银行在哪儿？'),('请问，医院在哪儿？','请问，医院在哪儿？'),('你去哪儿？','你去哪儿？')])

    def test_cache_changes_with_voice_text_rate_and_revision(self):
        clip = dict(text='好吧',voice='zh-CN-XiaoxiaoNeural',rate='-10%')
        key=audio_key(clip)
        self.assertEqual(key,audio_key(dict(clip)))
        for override in [dict(text='好的'),dict(voice='zh-CN-YunxiNeural'),dict(rate='+0%'),dict(revision=2)]:
            self.assertNotEqual(key,audio_key(dict(clip,**override)))

    def test_replacing_custom_recording_invalidates_cache(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'custom.mp3';p.write_bytes(b'first')
            one=audio_key({'file':str(p)})
            p.write_bytes(b'second')
            self.assertNotEqual(one,audio_key({'file':str(p)}))

    def test_sound_field_is_escaped_and_stored_separately(self):
        clip=dict(label='<好>',text='好',voice='zh-CN-XiaoxiaoNeural',rate='-10%')
        self.assertIn('&lt;好&gt; [sound:ankihelper_zh_',sound_field([clip]))
        self.assertIn('{{#ChineseAudio}}',TEMPLATE)

    def test_prepare_keeps_customized_assignments(self):
        with tempfile.TemporaryDirectory() as d:
            folder=Path(d)
            client=FakeAnki()
            prepare(client,folder,'Chinese')
            plan=read_json(folder/'plan.json')
            plan['notes']['101']['clips'][0]['voice']='zh-CN-YunxiNeural'
            write_json(folder/'plan.json',plan)
            prepare(client,folder,'Chinese')
            self.assertEqual(read_json(folder/'plan.json'),plan)

    def test_apply_refuses_wrong_profile_before_writes(self):
        with tempfile.TemporaryDirectory() as d:
            folder=Path(d)
            write_json(folder/'plan.json',{'root':'Chinese','profile':'Other','notes':{}})
            client=FakeAnki()
            with self.assertRaisesRegex(ValueError,'Wrong Anki profile'):
                apply(client,folder)
            self.assertEqual(client.mutations(),[])

    def test_apply_refuses_changed_front_before_upload(self):
        with tempfile.TemporaryDirectory() as d:
            folder=Path(d)
            client=FakeAnki()
            prepare(client,folder,'Chinese')
            client.notes[101]['fields']['Front']['value']='Changed'
            with self.assertRaisesRegex(ValueError,'Front changed'):
                apply(client,folder)
            self.assertNotIn('storeMediaFile',[call[0] for call in client.calls])

    def test_new_structured_note_allows_empty_audio_field(self):
        c=FakeAnki()
        c.models['Basic'].append('ChineseAudio')
        baseline={'profile':c.profile,'root':'Chinese','decks':{'1':'Chinese'},'notes':{}}
        result=sync.make_plan(c,{'1':'Chinese'},[dict(id='new:audio',deck=1,hanzi='左',pinyin='zuǒ',meaning='Left')],baseline,'Basic')
        self.assertEqual(result['conflicts'],[])
        self.assertEqual(result['operations'][0]['note']['fields']['ChineseAudio'],'')

if __name__ == '__main__':
    unittest.main()
