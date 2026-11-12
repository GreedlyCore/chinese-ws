"""Cached Mandarin audio: python -m anki_helper.audio --help."""
import argparse
import asyncio
import base64
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import html
from html.parser import HTMLParser
import json
from pathlib import Path
import random
import re
import subprocess

from .anki_connect import Client, deck_query, in_scope, snapshots
from .format import read_json, write_json
from .__main__ import lock

FIELD = 'ChineseAudio'
MARKER = '<!-- anki-helper-audio -->'
TEMPLATE = '\n' + MARKER + '\n{{#ChineseAudio}}<div style="text-align:center;margin-top:12px;">{{ChineseAudio}}</div>{{/ChineseAudio}}'
END_MARKER = '<!-- /anki-helper-audio -->'
VOICES = ['zh-CN-XiaoxiaoNeural', 'zh-CN-YunxiNeural']
SCHEDULE_FIELDS = ('cardId', 'interval', 'reps', 'lapses', 'due', 'type', 'queue', 'factor', 'left')
SLANG = dict(zip(['233','555','886','3Q','520','666','1314','99','9494','7456','4242'],
                 ['哈哈哈','呜呜呜','拜拜','谢谢','我爱你','六六六','一生一世','久久','就是就是','气死我了','是啊是啊']))

class PlainText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []
    def handle_data(self, data):
        self.parts.append(data)
    def handle_starttag(self, tag, attrs):
        if tag == 'br':
            self.parts.append('\n')
    def handle_endtag(self, tag):
        if tag in ('div', 'p'):
            self.parts.append('\n')

def plain(value):
    parser = PlainText()
    parser.feed(value)
    return ''.join(parser.parts).strip()

def speech_parts(front):
    text = plain(front)
    if text in SLANG:
        return [(text, SLANG[text])]
    if text == '没（有）':
        return [('没', '没'), ('没有', '没有')]
    # Expand the existing sentence with a bracketed list of place alternatives.
    match = re.search(r'^(.*?)\{(.*?)\}(.*?？)(.*)$', text, re.S)
    if match:
        prefix, alternatives, suffix, rest = match.groups()
        phrases = [prefix + term.strip() + suffix for term in alternatives.split('/')]
        phrases += [term.strip()+'？' for term in rest.split('？') if term.strip()]
        return [(term, term) for term in phrases]
    return [(part.strip(), part.strip()) for part in re.split(r'\s*/\s*|\n+', text) if part.strip()]

def audio_key(item):
    if item.get('file'):
        payload = Path(item['file']).expanduser().read_bytes()
        if Path(item['file']).suffix.lower() != '.mp3':
            raise ValueError('Custom recordings must be MP3 files')
    else:
        if not item.get('text') or not item.get('voice', '').startswith('zh-CN-'):
            raise ValueError('Speech needs text and a zh-CN Mandarin voice')
        payload = json.dumps([item['text'], item['voice'], item['rate'], item.get('revision', 1)], ensure_ascii=False).encode()
    if item.get('trim_silence'):
        payload += json.dumps(item['trim_silence'],sort_keys=True).encode()
    return 'ankihelper_zh_' + hashlib.sha256(payload).hexdigest()[:24] + '.mp3'

def trim_bounds(log, duration, leading_ms, trailing_ms):
    starts = [float(x) for x in re.findall(r'silence_start: ([0-9.]+)',log)]
    ends = [float(x) for x in re.findall(r'silence_end: ([0-9.]+)',log)]
    start = max(0,ends[0]-leading_ms/1000) if starts and ends and starts[0] < .01 else 0
    end = min(duration,starts[-1]+trailing_ms/1000) if starts and ends and ends[-1] >= duration-.05 else duration
    if end <= start:
        raise ValueError('No usable speech detected; refusing to trim')
    return start,end

def trim_mp3(source, target, settings):
    leading = settings.get('leading_ms',80)
    trailing = settings.get('trailing_ms',220)
    threshold = settings.get('threshold_db',-50)
    if not (0 <= leading <= 2000 and 0 <= trailing <= 2000 and -80 <= threshold <= -20):
        raise ValueError('Invalid silence trim settings')
    duration = float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration',
                                             '-of','default=nw=1:nk=1',str(source)],text=True))
    result = subprocess.run(['ffmpeg','-hide_banner','-i',str(source),'-af',
                             f'silencedetect=noise={threshold}dB:d=0.05','-f','null','-'],
                            capture_output=True,text=True,check=True)
    start,end = trim_bounds(result.stderr,duration,leading,trailing)
    subprocess.run(['ffmpeg','-v','error','-y','-i',str(source),'-ss',str(start),'-t',str(end-start),
                    '-c:a','libmp3lame','-q:a','3',str(target)],check=True)

def validate_mp3(path):
    result = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'a:0', '-show_entries',
                             'stream=codec_name:format=duration', '-of', 'json', str(path)],
                            capture_output=True, text=True, check=True)
    info = json.loads(result.stdout)
    if not info.get('streams') or info['streams'][0]['codec_name'] != 'mp3' or float(info['format']['duration']) <= 0:
        raise ValueError(f'Invalid MP3: {path}')

def prepare(client, directory, root):
    path = directory / 'plan.json'
    existing = read_json(path) if path.exists() else {'root':root, 'notes':{}}
    if existing['root'] != root:
        raise ValueError('Plan belongs to another root deck')
    profile = client.call('getActiveProfile')
    if existing.get('profile', profile) != profile:
        raise ValueError('Plan belongs to another Anki profile')
    existing['profile'] = profile
    live = snapshots(client, client.call('findNotes', query=deck_query(root)))
    if not live:
        raise ValueError('No notes found')
    pending = []
    for nid, note in live.items():
        if any(not in_scope(c['deck'],root) for c in note['cards']):
            raise ValueError(f'Note {nid} has cards outside {root}')
        if not {'Front','Back'} <= set(note['fields']):
            raise ValueError(f'Unsupported fields on {nid}')
        if nid in existing['notes']:
            if existing['notes'][nid]['front'] != note['fields']['Front']:
                raise ValueError(f'Front changed on {nid}; review its speech plan before re-preparing')
            continue
        parts = speech_parts(note['fields']['Front'])
        if not parts:
            raise ValueError(f'No speech found on {nid}')
        entry = {'front': note['fields']['Front'], 'clips': []}
        for label,text in parts:
            # Homophone prompts fix ambiguous isolated readings without extra words.
            spoken = {'炸': '札', '长': '常', '嗯，对': '嗯，对'}.get(text, text)
            clip = {'label':label, 'text':spoken, 'voice':'', 'rate':'-10%'}
            if existing.get('default_trim_silence'):
                clip['trim_silence'] = deepcopy(existing['default_trim_silence'])
            entry['clips'].append(clip)
            pending.append(clip)
        existing['notes'][nid] = entry
    voices = [VOICES[i % 2] for i in range(len(pending))]
    random.SystemRandom().shuffle(voices)
    for clip, voice in zip(pending, voices):
        clip['voice'] = voice
    write_json(path, existing)
    print(f'Prepared {len(existing["notes"])} notes; {len(pending)} new clips. Edit {path} to customize.', flush=True)

async def generate(directory, jobs):
    import edge_tts
    plan = read_json(directory/'plan.json')
    cache = directory/'media'
    cache.mkdir(exist_ok=True)
    unique = {}
    for note in plan['notes'].values():
        for clip in note['clips']:
            unique[audio_key(clip)] = clip
    semaphore = asyncio.Semaphore(jobs)
    done = 0
    async def one(filename, clip):
        nonlocal done
        async with semaphore:
            target = cache/filename
            if target.exists():
                validate_mp3(target)
            else:
                temp = target.with_suffix('.partial.mp3')
                for attempt in range(4):
                    try:
                        if clip.get('trim_silence'):
                            original = {k:v for k,v in clip.items() if k != 'trim_silence'}
                            source = cache/audio_key(original)
                            if not source.exists():
                                raw_temp = source.with_suffix('.raw.mp3')
                                if original.get('file'):
                                    raw_temp.write_bytes(Path(original['file']).expanduser().read_bytes())
                                else:
                                    await asyncio.wait_for(edge_tts.Communicate(original['text'],original['voice'],rate=original['rate']).save(str(raw_temp)),timeout=90)
                                validate_mp3(raw_temp)
                                raw_temp.replace(source)
                            trim_mp3(source,temp,clip['trim_silence'])
                        elif clip.get('file'):
                            temp.write_bytes(Path(clip['file']).expanduser().read_bytes())
                        else:
                            await asyncio.wait_for(edge_tts.Communicate(clip['text'], clip['voice'], rate=clip['rate']).save(str(temp)), timeout=90)
                        validate_mp3(temp)
                        temp.replace(target)
                        break
                    except Exception:
                        temp.unlink(missing_ok=True)
                        if attempt == 3:
                            raise
                        await asyncio.sleep(2 ** attempt)
            done += 1
            if done % 20 == 0 or done == len(unique):
                print(f'Audio ready: {done}/{len(unique)}', flush=True)
    await asyncio.gather(*(one(name, clip) for name,clip in unique.items()))

def sound_field(clips):
    return '<br>'.join(html.escape(clip['label']) + ' [sound:' + audio_key(clip) + ']' for clip in clips)

def playback_template(back, repeat):
    if not 1 <= repeat <= 10:
        raise ValueError('Repeat must be between 1 and 10')
    hidden = ''
    if repeat > 1:
        hidden = '<div style="display:none" aria-hidden="true">' + '{{ChineseAudio}}' * (repeat-1) + '</div>'
    block = TEMPLATE.replace('</div>{{/ChineseAudio}}', '</div>' + hidden + '{{/ChineseAudio}}') + END_MARKER
    if END_MARKER in back:
        return re.sub(re.escape('\n'+MARKER) + '.*?' + re.escape(END_MARKER), lambda _:block, back, flags=re.S)
    if TEMPLATE in back:
        return back.replace(TEMPLATE, block)
    if MARKER in back:
        raise ValueError('Unrecognized managed audio template; review before replacing')
    return back + block

def playback(client, directory, repeat):
    plan = read_json(directory/'plan.json')
    if client.call('getActiveProfile') != plan['profile']:
        raise ValueError('Wrong Anki profile')
    root = plan['root']
    live = snapshots(client,client.call('findNotes',query=deck_query(root)))
    if not live or any(not n['fields'].get(FIELD) for n in live.values()):
        raise ValueError('Install audio on all notes before configuring playback')
    models = {n['model'] for n in live.values()}
    templates = {m:client.call('modelTemplates',modelName=m) for m in models}
    updated = deepcopy(templates)
    for cards in updated.values():
        for card in cards.values():
            if FIELD in card['Front']:
                raise ValueError('Audio appears on a question template')
            card['Back'] = playback_template(card['Back'],repeat)
    decks = sorted({root} | {c['deck'] for n in live.values() for c in n['cards']})
    configs = {d:client.call('getDeckConfig',deck=d) for d in decks}
    before = directory/'backups'/('playback-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'))
    before.mkdir(parents=True)
    write_json(before/'before.json',{'templates':templates,'configs':configs,'notes':live})
    # Persist the desired setting so a later audio replacement keeps playback behavior.
    plan['playback_repeat'] = repeat
    write_json(directory/'plan.json',plan)
    for model,cards in updated.items():
        client.call('updateModelTemplates',model={'name':model,'templates':cards})
        if client.call('modelTemplates',modelName=model) != cards:
            raise ValueError('Template verification failed')
    config_map = {}
    for deck,config in configs.items():
        enabled = repeat > 1
        if config['autoplay'] == enabled:
            continue
        source = str(config['id'])
        if source not in config_map:
            name = f'{root} audio repeat {repeat} ({source})'
            target = client.call('cloneDeckConfigId',name=name,cloneFrom=config['id'])
            if not target:
                raise ValueError('Could not clone playback settings')
            replacement = deepcopy(config)
            replacement.update(id=target,name=name,autoplay=enabled)
            if not client.call('saveDeckConfig',config=replacement):
                raise ValueError('Could not save playback settings')
            config_map[source] = target
        if not client.call('setDeckConfigId',decks=[deck],configId=config_map[source]):
            raise ValueError('Could not assign playback settings')
    for deck in decks:
        if client.call('getDeckConfig',deck=deck)['autoplay'] != (repeat > 1):
            raise ValueError('Playback setting verification failed')
    if snapshots(client,live) != live:
        raise ValueError('Notes changed while configuring playback')
    print(f'Configured {repeat} answer-side plays for {len(live)} notes. Backup: {before}',flush=True)

def apply(client, directory):
    plan = read_json(directory/'plan.json')
    root = plan['root']
    if client.call('getActiveProfile') != plan.get('profile'):
        raise ValueError('Wrong Anki profile; run prepare on the intended profile first')
    if set(map(str,client.call('findNotes',query=deck_query(root)))) != set(plan['notes']):
        raise ValueError('Deck membership changed; run prepare and generate again')
    live = snapshots(client, plan['notes'])
    if set(live) != set(plan['notes']):
        raise ValueError('Notes missing; prepare again')
    files = set()
    for nid, note in live.items():
        if note['fields']['Front'] != plan['notes'][nid]['front']:
            raise ValueError(f'Front changed on {nid}; review speech first')
        if any(not in_scope(c['deck'],root) for c in note['cards']):
            raise ValueError(f'Note {nid} moved outside root deck')
        for clip in plan['notes'][nid]['clips']:
            filename = audio_key(clip)
            validate_mp3(directory/'media'/filename)
            files.add(filename)
    models = {note['model'] for note in live.values()}
    templates = {model:client.call('modelTemplates', modelName=model) for model in models}
    for model, cards in templates.items():
        for card in cards.values():
            if FIELD in card['Front']:
                raise ValueError(f'{model} already includes audio on its question side')
        if not any(MARKER in card['Back'] for card in cards.values()):
            if any(n['model'] == model and n['fields'].get(FIELD) for n in live.values()):
                raise ValueError(f'{model} has unmanaged ChineseAudio content; review before replacing it')
    decks = sorted({c['deck'] for n in live.values() for c in n['cards']} | {root})
    configs = {deck:client.call('getDeckConfig',deck=deck) for deck in decks}
    card_ids = [int(c['id']) for n in live.values() for c in n['cards']]
    def schedules():
        return {str(c['cardId']): {k:c.get(k) for k in SCHEDULE_FIELDS}
                for c in client.many('cardsInfo','cards',card_ids)}
    before_schedules = schedules()
    backup = directory/'backups'/datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    backup.mkdir(parents=True)
    write_json(backup/'before.json', {'notes':live,'templates':templates,'configs':configs,
                                     'schedules':before_schedules})
    # AnkiConnect may run in another filesystem, so use the helper's portable backup.
    from .sync import backup as collection_backup
    bundle_decks = {str(i+1):d for i,d in enumerate(decks)}
    collection_backup(client, backup, {'root':root,'notes':live}, bundle_decks, [], [])
    for index,filename in enumerate(sorted(files),1):
        encoded = base64.b64encode((directory/'media'/filename).read_bytes()).decode()
        stored = client.call('storeMediaFile', filename=filename, data=encoded)
        if stored != filename:
            raise ValueError(f'Unexpected media name: {stored}')
        if index % 50 == 0:
            print(f'Media uploaded: {index}/{len(files)}',flush=True)
    for model in sorted(models):
        if FIELD not in client.call('modelFieldNames',modelName=model):
            client.call('modelFieldAdd',modelName=model,fieldName=FIELD)
        updated = deepcopy(templates[model])
        for card in updated.values():
            card['Back'] = playback_template(card['Back'],plan.get('playback_repeat',1))
        client.call('updateModelTemplates', model={'name':model,'templates':updated})
        if client.call('modelTemplates',modelName=model) != updated:
            raise ValueError('Template verification failed')
    # Isolate playback settings to Chinese, preserving other decks' settings.
    autoplay = plan.get("playback_repeat",1) > 1
    config_map = {}
    for deck, config in configs.items():
        if config['autoplay'] == autoplay:
            continue
        source = str(config['id'])
        if source not in config_map:
            target = client.call('cloneDeckConfigId', name=f'{root} audio playback ({source})', cloneFrom=config['id'])
            if not target:
                raise ValueError('Could not clone deck settings')
            replacement = deepcopy(config)
            replacement.update(id=target, name=f'{root} audio playback ({source})', autoplay=autoplay)
            if not client.call('saveDeckConfig',config=replacement):
                raise ValueError('Could not save manual audio settings')
            config_map[source] = target
        if not client.call('setDeckConfigId',decks=[deck],configId=config_map[source]):
            raise ValueError('Could not assign manual audio settings')
    for index,(nid,note) in enumerate(live.items(),1):
        value = sound_field(plan['notes'][nid]['clips'])
        if note['fields'].get(FIELD) != value:
            current = snapshots(client,[nid])[nid]
            if current['fields'].get(FIELD,'') not in (note['fields'].get(FIELD,''),value):
                raise ValueError(f'Audio edited concurrently on {nid}; rerun after review')
            client.call('updateNoteFields',note={'id':int(nid),'fields':{FIELD:value}})
        if index % 50 == 0:
            print(f'Attached: {index}/{len(live)}',flush=True)
    after = snapshots(client,live)
    for nid, before in live.items():
        expected = deepcopy(before)
        expected['fields'][FIELD] = sound_field(plan['notes'][nid]['clips'])
        if after[nid] != expected:
            raise ValueError(f'Verification failed on {nid}')
    for filename in files:
        remote = client.call('retrieveMediaFile',filename=filename)
        if not remote or base64.b64decode(remote) != (directory/'media'/filename).read_bytes():
            raise ValueError(f'Media verification failed: {filename}')
    for deck in decks:
        if client.call('getDeckConfig',deck=deck)['autoplay'] != autoplay:
            raise ValueError(f'Playback setting mismatch: {deck}')
    if schedules() != before_schedules:
        raise ValueError('Review schedules changed during audio installation')
    write_json(directory/'applied.json',{'notes':len(live),'clips':len(files),'backup':str(backup)})
    print(f'Verified {len(live)} notes, {len(files)} MP3s. Backup: {backup}',flush=True)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',choices=['prepare','generate','apply','playback'])
    parser.add_argument('directory',type=Path)
    parser.add_argument('--deck',default='Chinese')
    parser.add_argument('--url',default='http://127.0.0.1:8765')
    parser.add_argument('--jobs',type=int,default=3)
    parser.add_argument('--repeat',type=int,default=3)
    args = parser.parse_args()
    if not 1 <= args.jobs <= 5:
        parser.error('--jobs must be between 1 and 5')
    if not 1 <= args.repeat <= 10:
        parser.error('--repeat must be between 1 and 10')
    with lock(args.directory):
        if args.command == 'prepare':
            prepare(Client(args.url),args.directory,args.deck)
        elif args.command == 'generate':
            asyncio.run(generate(args.directory,args.jobs))
        elif args.command == 'playback':
            playback(Client(args.url),args.directory,args.repeat)
        else:
            apply(Client(args.url),args.directory)

if __name__ == '__main__':
    main()
