"""Build a read-only graph from a captured Anki snapshot. Stdlib only."""
from pathlib import Path
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
import argparse, html, json, re, sys
from shape_data import character_shapes
ROOT=Path(__file__).resolve().parent
SOURCE=ROOT/'data/private/anki-snapshot.json'
BANLIST=ROOT/'banlist.txt'

def read_banlist():
    """Read exact Hanzi entries and deck: paths, ignoring blank/comment lines."""
    if not BANLIST.exists():
        return set(), set()
    lines = {
        line.strip()
        for line in BANLIST.read_text(encoding='utf-8-sig').splitlines()
        if line.strip() and not line.lstrip().startswith('#')
    }
    decks = {line[5:].strip() for line in lines if line.startswith('deck:')}
    if '' in decks:
        raise ValueError('A deck: banlist rule must include a deck name or path')
    return {line for line in lines if not line.startswith('deck:')}, decks

def deck_is_banned(deck, rules, root='Chinese'):
    """Match a full/root-relative path and its descendants at :: boundaries."""
    for rule in rules:
        full = rule if rule == root or rule.startswith(root+'::') else root+'::'+rule
        if deck == full or deck.startswith(full+'::'):
            return True
    return False

def refresh():
    """Capture current notes through AnkiConnect without modifying the collection."""
    sys.path.insert(0,str(ROOT.parent/'anki-helper'))
    from anki_helper.anki_connect import Client, deck_query, snapshots
    from anki_helper.format import write_json
    client=Client()
    client.call('version')
    profile=client.call('getActiveProfile')
    ids=client.call('findNotes',query=deck_query('Chinese'))
    notes=snapshots(client,ids)
    if set(notes)!={str(nid) for nid in ids}:
        raise ValueError('Anki did not return every requested note; snapshot not replaced')
    if client.call('getActiveProfile')!=profile:
        raise ValueError('Anki profile changed during capture; snapshot not replaced')
    write_json(SOURCE,dict(profile=profile,root='Chinese',capturedAt=datetime.now(timezone.utc).isoformat(),notes=notes))
    print(f'Captured {len(notes)} current Chinese notes from Anki (read only)')

def plain(s):
    return html.unescape(re.sub('<[^>]+>', '', s)).strip()

def fields(f):
    blocks=re.findall(r'<div\b[^>]*>(.*?)</div>',f.get('Back',''),re.S)
    return dict(hanzi=plain(f.get('Front','')),pinyin=plain(re.sub(r'</span>',' </span>',blocks[0])) if blocks else '',meaning=plain(blocks[1]) if len(blocks)>1 else '',hint=plain(blocks[2]) if len(blocks)>2 else '')

def build():
    if not SOURCE.exists():
        raise FileNotFoundError('No captured snapshot. Run python3 build_page.py --refresh with Anki open.')
    baseline=json.loads(SOURCE.read_text())
    notes=baseline['notes']
    banned, banned_decks=read_banlist()
    hidden_deck_notes=0
    hidden_deck_cards=0
    nodes={}; excluded=[]
    for nid,n in notes.items():
        if any(tag.casefold() == 'sensitive' for tag in n.get('tags', [])):
            continue
        cards=[c for c in n['cards'] if not deck_is_banned(c['deck'], banned_decks, baseline.get('root','Chinese'))]
        hidden_deck_cards += len(n['cards'])-len(cards)
        if not cards:
            hidden_deck_notes += 1
            continue
        d=fields(n['fields'])
        text=d['hanzi']
        if text in banned:
            continue
        variants=re.split(r'\s*/\s*',text)
        if text=='没（有）': variants=['没','没有']
        if text=='绘画 (画)': variants=['绘画','画']
        for i,w in enumerate(variants):
            if w in banned:
                continue
            if not re.fullmatch(r'[\u3400-\u9fff]+',w):
                excluded.append({'text':w,'reason':'Sentence, exercise, numeric slang, or non-Hanzi text'})
                continue
            node=nodes.setdefault(w,dict(id=w,pinyin=d.get('pinyin',''),meaning=d.get('meaning',''),hint=d.get('hint',''),decks=[],noteIds=[],component=False))
            if len(variants)>1:
                py=['huì huà','huà'] if text=='绘画 (画)' else re.split(r'\s*/\s*',d.get('pinyin',''))
                if len(py)==len(variants):node['pinyin']=py[i]
                else:node['pinyin']=d.get('pinyin','')+' (shared card)'
            node['decks']=sorted(set(node['decks']+[c['deck'].removeprefix('Chinese::') for c in cards]))
            node['noteIds']=sorted(set(node['noteIds']+[nid]))
    for w in list(nodes):
        for c in w:
            nodes.setdefault(c,dict(id=c,pinyin='',meaning='No standalone Anki card',hint='',decks=[],noteIds=[],component=True))
    edges=[]
    for b in nodes:
        for a in nodes:
            if len(a)>=len(b) or a not in b:continue
            if any(len(a)<len(m)<len(b) and a in m and m in b for m in nodes):continue
            ix=b.index(a); before=b[:ix]; after=b[ix+len(a):]
            edges.append(dict(source=a,target=b,before=before,after=after))
    captured=datetime.fromisoformat(baseline['capturedAt']).astimezone(ZoneInfo('Asia/Shanghai'))
    label=f'Anki snapshot · {captured:%d %b %Y %H:%M} Shanghai · offline'
    out=dict(nodes=list(nodes.values()),edges=edges,meta=dict(noteCount=len(notes),source=label,capturedAt=baseline['capturedAt'],live=False,excludedCount=len(excluded),excluded=excluded))
    out['meta'].update(hiddenDeckNoteCount=hidden_deck_notes, hiddenDeckCardCount=hidden_deck_cards)
    out['shapes'] = character_shapes(out['nodes'], ROOT/'data/ids.txt')
    dictionary = {entry['character']: entry for entry in
                  map(json.loads, (ROOT/'data/dictionary.txt').read_text().splitlines())}
    out['characterInfo'] = {}
    for node in out['nodes']:
        if len(node['id']) != 1:
            continue
        entry = dictionary.get(node['id'], {})
        readings = entry.get('pinyin', [])
        out['characterInfo'][node['id']] = dict(
            pinyin=node['pinyin'] or ' / '.join(readings),
            meaning=entry.get('definition', '') if node['component'] else node['meaning'],
            readings=readings, etymology=entry.get('etymology', {}))
    # Include dictionary information for shape parts even without vocabulary cards.
    component_chars = set(''.join(s['ids'] for s in out['shapes'].values()))
    out['componentInfo'] = {
        c: dict(pinyin=' / '.join(dictionary[c].get('pinyin', [])),
                meaning=dictionary[c].get('definition', ''))
        for c in sorted(component_chars) if c in dictionary
    }
    text=json.dumps(out,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')
    (ROOT/'dist/data.js').write_text('window.HANZI_DATA='+text+';\n')
    print(f'{len(notes)} snapshot notes → {len(nodes)} nodes, {len(edges)} links; {len(excluded)} non-vocabulary entries excluded; {len(banned)} entry and {len(banned_decks)} deck rules loaded; {hidden_deck_notes} notes / {hidden_deck_cards} cards excluded by deck')
    return out
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--refresh',action='store_true',help='Capture current Chinese notes from AnkiConnect first (read only)')
    args=parser.parse_args()
    if args.refresh:refresh()
    build()
