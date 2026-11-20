'use strict';
(() => {
  const data = window.HANZI_DATA;
  const byId = new Map(data.nodes.map(n => [n.id, n]));
  const chars = data.nodes.filter(n => Array.from(n.id).length === 1);
  const shapes = data.shapes, info = data.characterInfo, phonetics = window.PinyinSimilarity;
  const el = id => document.getElementById(id);
  const escape = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const normalize = s => s.normalize('NFD').replace(/\p{M}/gu, '').toLowerCase().replace(/\s/g, '');
  const layouts = {'⿰':'Left–right','⿱':'Top–bottom','⿲':'Three columns','⿳':'Three rows','⿴':'Full enclosure','⿵':'Enclosed from above','⿶':'Enclosed from below','⿷':'Enclosed from left','⿸':'Upper-left enclosure','⿹':'Upper-right enclosure','⿺':'Lower-left enclosure','⿻':'Overlapping'};
  let current = byId.has('他') ? '他' : chars[0]?.id;
  let soundView = false;
  function subtree(node) {
    return node.children.length ? `${node.part}(${node.children.map(subtree).join(' + ')})` : node.part;
  }
  function decomposition(shape) {
    const tree = shape.tree;
    return tree?.children.length ? `${tree.part} = ${tree.children.map(subtree).join(' + ')}` : shape.ids;
  }
  function decompositionPanel(shape, character) {
    const origin = character.etymology || {};
    const hint = (origin.hint || '').replace(/\s+/g, ' ').trim();
    const tree = shape.tree;
    const breakdown = tree?.children.length ? `<details class="shape-breakdown"><summary>View shape breakdown</summary><p lang="zh">${escape(decomposition(shape))}</p></details>` : '';
    if (origin.type === 'pictographic') {
      return `<div class="decomposition"><div class="eyebrow">PICTURE ORIGIN</div><p class="origin-hint">${escape(hint || 'A picture-based character.')}</p><p class="component-note">Learn this as a whole character; these strokes are not separate meaning or sound components.</p>${breakdown}</div>`;
    }
    if (!tree?.children.length) {
      return `<div class="decomposition"><p class="component-note">${shape.ids ? 'Learn this as a whole character.' : 'Component information is not available yet.'}</p></div>`;
    }
    const roleFor = part => {
      if (origin.type === 'pictophonetic' && origin.semantic === part) return 'Meaning clue';
      if (origin.type === 'pictophonetic' && origin.phonetic === part) return 'Sound clue';
      if (origin.type === 'ideographic' && hint.includes(part)) return 'Meaning clue';
      return 'Component';
    };
    const tiles = tree.children.map(child => {
      const part = child.part, role = child.children.length ? 'Component group' : roleFor(part);
      const detail = child.children.length ? {} : data.componentInfo?.[part] || {};
      return `<div class="component-tile${role === 'Sound clue' ? ' component-sound' : ''}"><span class="component-role">${role}</span><span class="component-symbol" lang="zh">${escape(subtree(child))}</span>${detail.pinyin ? `<span class="component-reading">${escape(detail.pinyin)}</span>` : ''}${detail.meaning ? `<span class="component-meaning">${escape(detail.meaning)}</span>` : ''}</div>`;
    });
    const hasSound = tree.children.some(child => !child.children.length && roleFor(child.part) === 'Sound clue');
    return `<div class="decomposition"><div class="component-equation"><span class="layout-symbol" lang="zh" role="img" aria-label="${escape(layouts[shape.structure] || 'Character layout')}">${escape(shape.structure)}</span><span class="component-equals" aria-hidden="true">=</span><div class="component-parts">${tiles.join('<span class="component-plus" aria-hidden="true">+</span>')}</div></div>${hint ? `<p class="origin-hint">${escape(hint)}</p>` : ''}<p class="component-note">${hasSound ? 'Sound clues may reflect older pronunciation; they do not always match the modern reading.' : 'No sound component is identified in this source.'}</p></div>`;
  }
  const eligible = n => !el('character-deck').value || n.decks.includes(el('character-deck').value) || (n.component && data.nodes.some(w => w.id.includes(n.id) && w.decks.includes(el('character-deck').value)));
  const pool = () => chars.filter(eligible);
  function list() {
    const q = normalize(el('character-search').value.trim());
    const items = pool().filter(n => normalize(n.id+info[n.id].pinyin+info[n.id].meaning).includes(q));
    el('character-list').innerHTML = items.map(n => `<button role="listitem" class="entry ${n.id===current?'active':''}" data-character="${escape(n.id)}" aria-label="Compare ${escape(n.id)}"><span class="hanzi" lang="zh">${escape(n.id)}</span><span><small>${escape(info[n.id].pinyin)}</small><small>${escape(info[n.id].meaning.slice(0,30))}</small></span></button>`).join('') || '<p class="empty">No characters match your search.</p>';
  }
  function choose(id) {current=id; list(); summary(); results();}
  function summary() {
    const n = info[current], s = shapes[current];
    el('character-summary').innerHTML = `<div class="character-selected"><span class="character-glyph" lang="zh">${escape(current)}</span><div><div class="eyebrow">SELECTED CHARACTER</div><h2>${escape(n.pinyin)}</h2><p>${escape(n.meaning)}</p><button class="explore-words" data-word-family="${escape(current)}">Explore words</button></div></div>${soundView?`<div class="decomposition"><p>Compare readings: ${n.readings.map(escape).join(' / ')}</p></div>`:decompositionPanel(s,n)}`;
    const previous = el('character-part').value;
    el('character-part').innerHTML = s.parts.length ? [...new Set(s.parts)].map(p => `<option value="${escape(p)}">${escape(p)}</option>`).join('') : '<option value="">No direct components</option>';
    if(s.parts.includes(previous)) el('character-part').value=previous;
  }
  function soundReason(match) {
    const {a,b}=match;
    const changes=[];
    if(a.initial!==b.initial) changes.push(`initial ${a.initial||'∅'} / ${b.initial||'∅'}`);
    if(a.final!==b.final) changes.push(`final ${a.final} / ${b.final}`);
    if(!el('ignore-tones').checked && a.tone!==b.tone) changes.push(`tone ${a.tone} / ${b.tone}`);
    return changes.length ? changes.join(' · ') : el('ignore-tones').checked ? 'Same syllable (tones ignored)' : 'Same pronunciation';
  }
  function results() {
    const source = shapes[current], mode = soundView?'sound':el('character-mode').value;
    el('mode-control').hidden = soundView;
    el('part-control').hidden = mode!=='parts';
    el('position-control').hidden = mode!=='parts';
    el('tone-control').hidden = !soundView;
    const part = el('character-part').value;
    const position = el('same-position').checked;
    const entries = pool().filter(n=>n.id!==current).flatMap(n => {
      const target = shapes[n.id];
      if(soundView) {
        const match=phonetics.best(info[current].readings,info[n.id].readings,el('ignore-tones').checked);
        return match && match.score>0 ? [{n,target,score:match.score,reason:soundReason(match),shared:[],match}] : [];
      }
      if (!source.expanded || !target.expanded) return [];
      const distance = phonetics.distance(source.expanded, target.expanded);
      const length = Math.max(Array.from(source.expanded).length, Array.from(target.expanded).length);
      const score = 100*(1-distance/length);
      if(score<=0) return [];
      if (mode==='structure' && (!source.structure || source.structure!==target.structure)) return [];
      if (mode==='parts' && (!part || !target.parts.includes(part) || (position && (source.structure!==target.structure || !source.tree.children.some((child,i)=>child.part===part && target.tree?.children[i]?.part===part))))) return [];
      const shared = source.parts.filter(p=>target.parts.includes(p));
      const reason = mode==='parts' ? `Shared ${part}${position?' in the same position':''}` : mode==='structure' ? layouts[target.structure] : `${distance} IDS edit${distance===1?'':'s'} / ${length} symbols`;
      return [{n,target,score,reason,shared}];
    }).sort((a,b)=>b.score-a.score || a.n.id.localeCompare(b.n.id,'zh'));
    const shown = entries.slice(0,Number(el('character-limit').value)||12);
    el('character-count').textContent = `${shown.length} closest ${soundView?'sounds':'shapes'} to ${current} in this deck · strongest matches first`;
    el('character-results').innerHTML = shown.map(({n,target,score,reason,shared,match},i)=>`<button class="character-card" data-character="${escape(n.id)}" aria-label="Compare ${escape(n.id)}, similarity to ${escape(current)} ${score.toFixed(1)} out of 100"><span class="character-card-top"><span class="character-glyph" lang="zh">${escape(n.id)}</span><span class="shape-score">${score.toFixed(1)}</span></span><strong>${escape(info[n.id].pinyin)}</strong><span>${escape(info[n.id].meaning)}</span>${match?`<span class="matched-reading">${escape(match.a.reading)} / ${escape(match.b.reading)}</span>`:''}<span class="match-reason">${escape(reason)}</span>${soundView?'':`<span class="ids-sequence" lang="zh">${escape(decomposition(target))}</span>`}${shared.length?`<small>Shared direct parts: ${[...new Set(shared)].map(escape).join(' · ')}</small>`:''}</button>`).join('') || `<p class="empty">No ${soundView?'pronunciation':'shape'} matches for ${escape(current)} in this deck. Try another character, component, or deck.</p>`;
  }
  function switchView(view) {
    soundView=view==='sound';
    el('words-panel').hidden = view!=='words';
    el('characters-panel').hidden = view!=='characters' && view!=='sound';
    el('overview-panel').hidden = view!=='overview';
    document.querySelector('footer').hidden = view==='overview';
    for(const name of ['words','characters','sound','overview']) el(name+'-tab').setAttribute('aria-pressed',String(view===name));
    el('characters-heading').textContent=soundView?'Find a familiar sound.':'Find a familiar shape.';
    el('character-intro').textContent=`Select a character to find its closest ${soundView?'pronunciations':'shapes'} in your collection.`;
    el('shape-method').hidden=soundView;
    el('sound-method').hidden=!soundView;
    if(view==='words') window.dispatchEvent(new Event('resize'));
    else if(view!=='overview') {summary();results();}
  }
  for(const name of ['words','characters','sound','overview']) el(name+'-tab').addEventListener('click',()=>switchView(name));
  document.addEventListener('click',event=>{
    const char = event.target.closest('[data-character]');
    if(char) choose(char.dataset.character);
    const word = event.target.closest('[data-word-family]');
    if(word) {el('deck').value=''; switchView('words'); window.exploreWordCharacter(word.dataset.wordFamily);}
  });
  [...el('deck').options].slice(1).forEach(option=>el('character-deck').appendChild(option.cloneNode(true)));
  el('character-deck').addEventListener('change',()=>{const available=pool();if(!available.some(n=>n.id===current)&&available.length)current=available[0].id;list();summary();results();});
  el('character-search').addEventListener('input',list);
  el('character-search').addEventListener('keydown',e=>{if(e.key==='Enter'){const first=el('character-list').querySelector('[data-character]');if(first)choose(first.dataset.character);}});
  ['character-mode','character-part','same-position','character-limit','ignore-tones'].forEach(id=>el(id).addEventListener('change',results));
  const covered=chars.filter(n=>shapes[n.id].ids).length;
  el('character-coverage').innerHTML=`<div><b>${chars.length}</b><span>collection characters</span></div><div><b>${covered}</b><span>with IDS data</span></div>`;
  // Shuffle once per page load; filtering keeps that session's order.
  // Only actual cards from the build's allowed vocabulary enter this pool.
  const overviewWords = data.nodes.filter(n=>!n.component);
  for(let i=overviewWords.length-1;i>0;i--) {
    const j=Math.floor(Math.random()*(i+1));
    [overviewWords[i],overviewWords[j]]=[overviewWords[j],overviewWords[i]];
  }
  const markKey='hanzi-overview-marks';
  let marks={};
  try {
    const saved=JSON.parse(localStorage.getItem(markKey));
    if(saved && typeof saved==='object' && !Array.isArray(saved)) marks=saved;
  } catch(e) {}
  const markFor=id=>marks[id]==='check'?'check':marks[id]==='cross'?'cross':'';
  const markLabel=id=>markFor(id)==='check'?'Checked':markFor(id)==='cross'?'Needs review':'Unmarked';
  const markEmoji=id=>markFor(id)==='check'?'✅':markFor(id)==='cross'?'❌':'';
  const overviewDecks=[...new Set(overviewWords.flatMap(n=>n.decks))].sort();
  el('overview-deck').innerHTML='<option value="">All decks</option>'+overviewDecks.map(d=>`<option value="${escape(d)}">${escape(d)}</option>`).join('');
  function overviewGrid() {
    const deck=el('overview-deck').value;
    el('overview-grid').innerHTML=overviewWords
      .filter(n=>!deck || n.decks.some(d=>d===deck || d.startsWith(deck+'::')))
      .map(n=>`<div role="listitem"><button type="button" class="overview-word" data-overview-word="${escape(n.id)}" aria-label="${escape(n.id)}: ${markLabel(n.id)}"><span class="overview-mark" aria-hidden="true">${markEmoji(n.id)}</span><span class="overview-hanzi" lang="zh">${escape(n.id)}</span><span class="overview-pinyin">${escape(n.pinyin.replace(/ \(shared card\)$/, ''))}</span></button></div>`).join('');
  }
  el('overview-deck').addEventListener('change',overviewGrid);
  el('overview-grid').addEventListener('click',event=>{
    const button=event.target.closest('[data-overview-word]');
    if(!button) return;
    const id=button.dataset.overviewWord;
    if(!overviewWords.some(n=>n.id===id)) return;
    marks[id]=markFor(id)==='check'?'cross':'check';
    button.querySelector('.overview-mark').textContent=markEmoji(id);
    button.setAttribute('aria-label',`${id}: ${markLabel(id)}`);
    try {localStorage.setItem(markKey,JSON.stringify(marks));} catch(e) {}
  });
  overviewGrid();
  list(); summary(); results();
})();
