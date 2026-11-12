"""Build a read-only graph from a captured Anki snapshot. Stdlib only."""
from pathlib import Path
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
import argparse, html, json, re, sys
ROOT=Path(__file__).resolve().parent
SOURCE=ROOT/'data/anki-snapshot.json'
BANLIST=ROOT/'banlist.txt'

def read_banlist():
    """Read exact entries to hide, one per line; blank lines and comments are ignored."""
    if not BANLIST.exists():
        return set()
    return {
        line.strip()
        for line in BANLIST.read_text(encoding='utf-8-sig').splitlines()
        if line.strip() and not line.lstrip().startswith('#')
    }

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
    banned=read_banlist()
    nodes={}; excluded=[]
    for nid,n in notes.items():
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
            node['decks']=sorted(set(node['decks']+[c['deck'].removeprefix('Chinese::') for c in n['cards']]))
            node['noteIds']=sorted(set(node['noteIds']+[nid]))
    for w in list(nodes):
        for c in w:
            nodes.setdefault(c,dict(id=c,pinyin='',meaning='Character found inside your vocabulary',hint='',decks=[],noteIds=[],component=True))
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
    text=json.dumps(out,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')
    (ROOT/'dist/data.js').write_text('window.HANZI_DATA='+text+';\n')
    print(f'{len(notes)} notes → {len(nodes)} nodes, {len(edges)} links; {len(excluded)} non-vocabulary entries excluded; {len(banned)} banlist entries loaded')
    return out
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--refresh',action='store_true',help='Capture current Chinese notes from AnkiConnect first (read only)')
    args=parser.parse_args()
    if args.refresh:refresh()
    build()
