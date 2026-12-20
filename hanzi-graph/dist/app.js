'use strict';
const D = window.HANZI_DATA;
const nodes = new Map(D.nodes.map(n => [n.id, n]));
const $ = id => document.getElementById(id);
const scopeControl = $('connection-scope');
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const degree = id => D.edges.filter(e => e.source === id || e.target === id).length;
const requestedWord = new URLSearchParams(location.search).get('word');
let selected = nodes.has(requestedWord) ? requestedWord : nodes.has('学') ? '学' : D.nodes[0].id;
let overview = false;
let connectionScope = 'local';
const eligible = n => !$('deck').value || n.decks.includes($('deck').value) || (n.component && D.nodes.some(w => w.id.includes(n.id) && w.decks.includes($('deck').value)));
const localConnections = () => Boolean($('deck').value) && connectionScope === 'local';
const fold = s => s.normalize('NFD').replace(/\p{M}/gu,'').toLowerCase().replace(/\s/g,'');
// Prefer the everyday sense where the dictionary lists a rarer sense first.
const commonGlosses = {
  '关': 'to close; to turn off', '条': 'strip; measure word for long things',
  '学': 'to learn; to study', '生': 'to be born; life', '办': 'to handle; to do',
  '室': 'room', '超': 'to exceed; to surpass', '亮': 'bright',
  '阳': 'sun; sunny', '阴': 'shade; cloudy', '刮': 'to scrape; to blow (wind)',
  '眼': 'eye', '今': 'now; present', '机': 'machine; device',
  '片': 'slice; sheet', '记': 'to remember; to record', '周': 'week; around',
  '环': 'ring; loop', '副': 'pair; set (measure word)', '票': 'ticket; ballot',
  '发': 'to send; to issue', '经': 'to pass through; to undergo',
};
function wordInfo(node) {
  if (!node.component) return node;
  const entry = D.characterInfo?.[node.id];
  return {
    pinyin: entry?.pinyin || '',
    meaning: commonGlosses[node.id] || entry?.meaning?.split(';')[0].trim() || '',
  };
}
function library() {
  const q = fold($('search').value.trim());
  const list = D.nodes.filter(n => {
    if (!eligible(n)) return false;
    if (!q) return n.id.length === 1 && degree(n.id) > 0;
    const {pinyin, meaning} = wordInfo(n);
    return fold(n.id + pinyin + meaning).includes(q);
  })
    .sort((a,b) => degree(b.id)-degree(a.id) || a.id.localeCompare(b.id,'zh'));
  $('list-title').textContent = q ? 'MATCHES' : 'CHARACTERS';
  $('list-count').textContent = list.length;
  $('library-list').innerHTML = list.length ? list.map(n => {
    const {pinyin, meaning} = wordInfo(n);
    return `<button class="entry ${n.id === selected ? 'active' : ''}" data-id="${esc(n.id)}" role="listitem" aria-label="Explore ${esc(n.id)}"><span class="hanzi">${esc(n.id)}</span><span><small>${esc(pinyin || 'Appears inside a word')}</small><small>${esc(meaning.slice(0,24))}</small></span><span class="badge">${degree(n.id)}</span></button>`;
  }).join('') : '<p class="empty">No matches. Try another character, meaning, or deck.</p>';
}
function scopedEdges(list) {
  const edges=[];
  for(const b of list) for(const a of list) {
    if(a.id.length>=b.id.length || !b.id.includes(a.id))continue;
    if(list.some(m=>m.id.length>a.id.length && m.id.length<b.id.length && m.id.includes(a.id) && b.id.includes(m.id)))continue;
    const i=b.id.indexOf(a.id);
    edges.push({source:a.id,target:b.id,before:b.id.slice(0,i),after:b.id.slice(i+a.id.length)});
  }
  return edges;
}
function equation(e) {return `${e.before ? e.before+' + ' : ''}${e.source}${e.after ? ' + '+e.after : ''} → ${e.target}`;}
function graphEdges(visible) {
  if (localConnections()) return scopedEdges(visible);
  const ids = new Set(visible.map(n => n.id));
  return D.edges.filter(e => ids.has(e.source) && ids.has(e.target));
}
function detail() {
  const n = nodes.get(selected);
  const {pinyin, meaning} = wordInfo(n);
  const edges = graphEdges(family(false)).filter(e => e.source === selected || e.target === selected);
  $('detail').innerHTML = `<div class="eyebrow">${n.component ? 'CHARACTER FROM A WORD' : 'ANKI CARD'}</div><div class="big" lang="zh">${esc(n.id)}</div><div class="pinyin">${esc(pinyin)}</div><div class="meaning">${esc(meaning)}</div><span class="chip">${n.component ? 'Dictionary' : n.id.length === 1 ? 'Character card' : 'Vocabulary card'}</span>${n.decks.map(d=>`<small>${esc(d)}</small>`).join('')}<hr><div class="eyebrow">CONNECTIONS</div><div class="relations">${edges.length ? edges.map(e => `<button class="connection" data-id="${esc(e.source === selected ? e.target : e.source)}">${esc(equation(e))}<small>${esc(wordInfo(nodes.get(e.target)).meaning)}</small></button>`).join('') : '<p class="empty">No related entries in this view.</p>'}</div>${n.hint ? `<hr><div class="eyebrow">CARD HINT</div><p class="hint">${esc(n.hint)}</p>` : ''}`;
}
function family(showAll = overview) {
  return D.nodes.filter(n => (!localConnections() || eligible(n)) &&
    (showAll || n.id.includes(selected) || selected.includes(n.id)));
}
// Use one coordinate unit per CSS pixel. Node rectangles and connector ends
// share the same geometry, including after zooming or resizing.
function arrange(visible, edges) {
  const levels = [...new Set(visible.map(n=>n.id.length))].sort((a,b)=>a-b);
  const groups = levels.map(k=>visible.filter(n=>n.id.length===k).sort((a,b)=>a.id.localeCompare(b.id,'zh')));
  const order = new Map();
  const update = ()=>groups.forEach(g=>g.forEach((n,i)=>order.set(n.id,i-(g.length-1)/2)));
  update();
  // Barycentric sweeps place related words beside one another, reducing crossings.
  for(let sweep=0;sweep<8;sweep++) {
    const direction=sweep%2 ? -1 : 1;
    const indices=groups.map((_,i)=>i);if(direction<0)indices.reverse();
    for(const i of indices) {
      const neighbors=id=>edges.filter(e=>direction>0?e.target===id:e.source===id).map(e=>order.get(direction>0?e.source:e.target));
      const score=n=>{const ns=neighbors(n.id);return ns.length?ns.reduce((a,b)=>a+b,0)/ns.length:order.get(n.id);};
      groups[i].sort((a,b)=>score(a)-score(b)||a.id.localeCompare(b.id,'zh'));update();
    }
  }
  const positions=new Map();let x=0;
  const widths=groups.map(g=>Math.max(...g.map(n=>Math.max(90,n.id.length*23+32))));
  const rows=Math.max(...groups.map(g=>g.length),1),height=Math.max(390,rows*100+100);
  groups.forEach((g,i)=>{const w=widths[i];x+=w/2;g.forEach((n,j)=>positions.set(n.id,{x,y:(height/2)+(j-(g.length-1)/2)*100,w:Math.max(90,n.id.length*23+32),h:62}));x+=w/2+150;});
  return {positions,groups,width:x-150+200,height};
}
function draw() {
  if (!window.Plotly) {$('graph').textContent = 'Plotly is missing. Keep plotly.min.js beside this page, or open Hanzi-Words.html.';return;}
  const style=getComputedStyle(document.documentElement),colorVar=name=>style.getPropertyValue(name).trim();
  const visible=family(),edges=graphEdges(visible);
  const {positions:pos,groups,width,height}=arrange(visible,edges);
  const viewport=$('graph').parentElement;
  const available=Math.max(300,viewport.clientWidth||700);
  // Grow the canvas instead of shrinking the text. Crowded families scroll.
  const canvasWidth=Math.max(available,width),canvasHeight=height;
  const shapes=[],annotations=[],edgeX=[],edgeY=[],edgeText=[];
  const active=e=>e.source===selected||e.target===selected;
  for(const e of [...edges].sort((a,b)=>Number(active(a))-Number(active(b)))) {
    const a=pos.get(e.source),b=pos.get(e.target),x0=a.x+a.w/2+3,x1=b.x-b.w/2-8;
    const c=(x1-x0)*.5,color=active(e)?colorVar('--graph-active-edge'):colorVar('--graph-edge');
    shapes.push({type:'path',path:`M ${x0},${a.y} C ${x0+c},${a.y} ${x1-c},${b.y} ${x1},${b.y}`,line:{color,width:active(e)?1.8:1.1},layer:'below'});
    // One small arrowhead follows the horizontal tangent at the card boundary.
    shapes.push({type:'path',path:`M ${x1-5},${b.y-3} L ${x1},${b.y} L ${x1-5},${b.y+3}`,line:{color,width:1.4},layer:'below'});
    edgeX.push((x0+x1)/2);edgeY.push((a.y+b.y)/2);edgeText.push(esc(equation(e)));
    if(!overview && active(e)) {
      // The target word already shows which characters were added; omit redundant edge labels.
    }
  }
  for(const n of visible) {
    const p=pos.get(n.id),isSelected=n.id===selected;
    shapes.push({type:'rect',x0:p.x-p.w/2,x1:p.x+p.w/2,y0:p.y-p.h/2,y1:p.y+p.h/2,fillcolor:isSelected?colorVar('--graph-selected'):n.component?colorVar('--graph-component'):colorVar('--surface'),line:{color:isSelected?colorVar('--graph-active'):colorVar('--graph-border'),width:isSelected?1.8:1,dash:n.component?'dot':'solid'},layer:'below'});
  }
  groups.forEach(g=>{const p=pos.get(g[0].id);annotations.push({x:p.x,y:20,text:g[0].id.length===1?'CHARACTERS':g[0].id.length+' CHARACTERS',showarrow:false,font:{size:9,color:colorVar('--graph-heading')},yanchor:'top'});});
  const trace={type:'scatter',mode:'markers+text',x:visible.map(n=>pos.get(n.id).x),y:visible.map(n=>pos.get(n.id).y-6),text:visible.map(n=>esc(n.id)),customdata:visible.map(n=>n.id),textposition:'middle center',textfont:{size:21,color:colorVar('--ink'),family:'Noto Sans CJK SC, Microsoft YaHei, sans-serif'},marker:{size:48,color:'rgba(0,0,0,0)'},hovertext:visible.map(n=>`${esc(wordInfo(n).meaning)}<br>${n.component?'Inside a word':'Anki card'}`),hovertemplate:'%{hovertext}<extra></extra>'};
  const readingText = visible.map(n => {
    const reading = wordInfo(n).pinyin || (n.component ? 'inside a word' : 'Anki entry');
    return esc(reading.length < 25 ? reading : 'Anki entry');
  });
  const readings={type:'scatter',mode:'text',x:visible.map(n=>pos.get(n.id).x),y:visible.map(n=>pos.get(n.id).y+17),text:readingText,customdata:visible.map(n=>n.id),textfont:{size:10,color:colorVar('--graph-reading')},hoverinfo:'skip'};
  const edgeHover={type:'scatter',mode:'markers',x:edgeX,y:edgeY,marker:{size:14,color:'rgba(0,0,0,0)'},text:edgeText,hovertemplate:'%{text}<extra></extra>'};
  $('family-title').innerHTML=overview?'All connections':`${esc(selected)} <span>related entries</span>`;
  $('overview').textContent=overview?'Word family':'All connections';
  $('shown').textContent=`${visible.length} nodes · ${edges.length} links`;
  Plotly.react('graph',[edgeHover,trace,readings],{width:canvasWidth,height:canvasHeight,margin:{l:50,r:50,t:0,b:0},paper_bgcolor:colorVar('--surface'),plot_bgcolor:colorVar('--surface'),showlegend:false,dragmode:'pan',xaxis:{visible:false,range:[-50,canvasWidth-150]},yaxis:{visible:false,range:[height,0]},shapes,annotations,hoverlabel:{bgcolor:colorVar('--surface'),bordercolor:colorVar('--graph-border'),font:{color:colorVar('--ink'),size:13}},font:{family:'system-ui'},clickmode:'event'},{responsive:false,scrollZoom:false,displayModeBar:false}).then(()=>{
    $('graph').removeAllListeners('plotly_click');
    $('graph').on('plotly_click',ev=>{const id=ev.points?.find(p=>p.customdata)?.customdata;if(nodes.has(id))choose(id);});
    if(!overview){const p=pos.get(selected);viewport.scrollTop=Math.max(0,p.y-viewport.clientHeight/2);}
  }).catch(err=>{console.error(err);$('graph').textContent='The graph could not render. Reload the page to retry.';});
}
function rememberWord() {
  if (location.protocol === 'file:') return;
  const url = new URL(location.href);
  url.searchParams.set('word', selected);
  history.replaceState(null, '', url);
}

function choose(id) {
  selected = id;
  overview = false;
  rememberWord();
  updateConnectionControl();
  library();
  detail();
  draw();
}
$('stats').innerHTML=`<div><b>${D.nodes.filter(n=>n.id.length===1).length}</b><span>characters</span></div><div><b>${D.nodes.filter(n=>n.id.length>1).length}</b><span>words & expressions</span></div><div><b>${D.edges.length}</b><span>connections</span></div>`;
const decks=[...new Set(D.nodes.flatMap(n=>n.decks))].sort();
decks.forEach(d=>{const o=document.createElement('option');o.value=d;o.textContent=d;$('deck').appendChild(o);});
$('source').textContent=`${D.meta.source} · ${D.meta.noteCount} notes`;
$('source').title=`${D.meta.excludedCount} sentence, exercise, numeric, or mixed-text entries omitted. Components without cards are marked. Only notes captured from Anki are included. Pinyin and meanings are copied from your cards. This is character addition, not historical etymology.`;
$('search').addEventListener('input',library);
$('search').addEventListener('keydown',e=>{if(e.key==='Enter'){const match=$('library-list').querySelector('[data-id]');if(match)choose(match.dataset.id);}});
function returnToStartingDeck() {
  if (!eligible(nodes.get(selected))) {
    selected = D.nodes.filter(eligible).sort((a, b) => degree(b.id) - degree(a.id))[0]?.id || selected;
    rememberWord();
  }
}
function updateConnectionControl() {
  if (!scopeControl) return;
  scopeControl.disabled = !$('deck').value;
  scopeControl.value = scopeControl.disabled ? 'global' : connectionScope;
}
$('deck').addEventListener('change', () => {
  returnToStartingDeck();
  updateConnectionControl();
  library();
  detail();
  draw();
});
scopeControl?.addEventListener('change', () => {
  connectionScope = scopeControl.value;
  if (localConnections()) returnToStartingDeck();
  library();
  detail();
  draw();
});
document.addEventListener('click',e=>{const button=e.target.closest('[data-id]');if(button&&nodes.has(button.dataset.id))choose(button.dataset.id);});
$('reset').addEventListener('click',()=>{draw();$('graph').parentElement.scrollLeft=0;});
let resizeTimer;window.addEventListener('resize',()=>{clearTimeout(resizeTimer);resizeTimer=setTimeout(draw,150);});
$('overview').addEventListener('click',()=>{overview=!overview;draw();});
function applyTheme(dark,save=false){
  document.documentElement.dataset.theme=dark?'dark':'light';
  const button=$('theme-toggle');button.textContent=dark?'☀ Light':'☾ Night';
  button.setAttribute('aria-pressed',String(dark));
  button.setAttribute('aria-label',dark?'Switch to light theme':'Switch to night theme');
  button.title=button.getAttribute('aria-label');
  document.querySelector('meta[name="theme-color"]').content=dark?'#111a16':'#eeeee5';
  if(save){try{localStorage.setItem('hanzi-theme',dark?'dark':'light');}catch(e){}}
}
applyTheme(document.documentElement.dataset.theme==='dark');
$('theme-toggle').addEventListener('click',()=>{applyTheme(document.documentElement.dataset.theme!=='dark',true);draw();});
updateConnectionControl();library();detail();draw();
// Narrow bridge used by the character comparison tab.
window.exploreWordCharacter = choose;
