// Behavioral checks with a minimal DOM adapter; no browser dependency.
const {readFileSync} = require('node:fs');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const path = require('node:path');
const root = path.join(__dirname,'../dist');
const elements = new Map();
function element(id) {
  if(!elements.has(id)) elements.set(id, {
    value: {'character-mode':'shape','character-limit':'12'}[id] || '',
    hidden:false, checked:false, options:[], listeners:{}, attrs:{},
    addEventListener(type,fn){this.listeners[type]=fn;},
    setAttribute(k,v){this.attrs[k]=v;},
    appendChild(o){this.options.push(o);},
    set innerHTML(v){this.html=v;if(id==='character-part')this.value=v.match(/value="([^"]*)"/)?.[1]||'';},
    get innerHTML(){return this.html;}
  });
  return elements.get(id);
}
const document={getElementById:element, querySelector(selector){return element(selector);}, addEventListener(type,fn){this[type]=fn;}};
const window={dispatchEvent(){}, exploreWordCharacter(id){this.explored=id;}};
const savedStorage=new Map();
const localStorage={getItem(key){return savedStorage.get(key)??null;},setItem(key,value){savedStorage.set(key,value);}};
let randomValue=0;
let shuffleCalls=0;
const seededMath=Object.create(Math);
seededMath.random=()=>{shuffleCalls++;return randomValue;};
const context=vm.createContext({window,document,localStorage,Math:seededMath,Event:class{}});
vm.runInContext(readFileSync(path.join(root,'data.js'),'utf8'), context);
vm.runInContext(readFileSync(path.join(root,'pinyin.js'),'utf8'), context);
vm.runInContext(readFileSync(path.join(root,'characters.js'),'utf8'), context);
const change=(id,value)=>{element(id).value=value;element(id).listeners.change();};
assert.match(element('character-summary').html,/component-symbol" lang="zh">亻/);
assert.match(element('character-summary').html,/component-symbol" lang="zh">也/);
assert.doesNotMatch(element('character-summary').html,/Direct parts:|<strong>Left–right/);
assert.match(element('character-summary').html,/No sound component is identified/);
assert.match(element('character-results').html,/class="shape-score">\d+\.\d<\/span>/);
assert.doesNotMatch(element('character-results').html,/#1 closest|<small>to /);
change('character-mode','parts');
change('character-part','也');
assert.match(element('character-results').html,/data-character="她"/);
assert.match(element('character-results').html,/data-character="地"/);
assert.doesNotMatch(element('character-results').html,/data-character="他"/);
element('same-position').checked=true;
element('same-position').listeners.change();
assert.match(element('character-results').html,/data-character="她"/);
change('character-mode','structure');
assert.match(element('character-count').textContent,/closest shapes to 他/);
change('character-mode','shape');
change('character-limit','6');
assert.equal((element('character-results').html.match(/class="character-card"/g)||[]).length,6);
assert.match(element('character-count').textContent,/6 closest shapes to 他/);
assert.doesNotMatch(element('character-results').html,/Inside a word|No standalone card/);
change('character-mode','parts');
change('character-part','也');
assert.match(element('character-results').html,/⿰ = 女 \+ 也/);
assert.match(element('character-results').html,/⿰ = 土 \+ 也/);
function select(id) {
  document.click({target:{closest(selector){return selector==='[data-character]'?{dataset:{character:id}}:null;}}});
}
select('鸡');
assert.match(element('character-summary').html,/component-symbol" lang="zh">又/);
assert.match(element('character-summary').html,/component-symbol" lang="zh">鸟/);
assert.doesNotMatch(element('character-summary').html,/Inside a word|No standalone/);
select('妈');
assert.match(element('character-summary').html,/Meaning clue<\/span><span class="component-symbol" lang="zh">女/);
assert.match(element('character-summary').html,/Sound clue<\/span><span class="component-symbol" lang="zh">马/);
assert.match(element('character-summary').html,/mǎ/);
select('水');
assert.match(element('character-summary').html,/PICTURE ORIGIN/);
assert.match(element('character-summary').html,/<details class="shape-breakdown">/);
assert.doesNotMatch(element('character-summary').html,/Direct parts:|component-tile|Sound clue/);
element('sound-tab').listeners.click();
assert.equal(element('sound-tab').attrs['aria-pressed'],'true');
assert.equal(element('mode-control').hidden,true);
select('他');
assert.match(element('character-results').html,/data-character="她"/);
assert.match(element('character-results').html,/Same pronunciation/);
assert.match(element('character-count').textContent,/closest sounds to 他/);
select('北');
assert.match(element('character-count').textContent,/closest sounds to 北/);
assert.doesNotMatch(element('character-results').html,/data-character="北"/);
const p = window.PinyinSimilarity;
assert.equal(p.compare('běi','bei3').score,100);
assert.equal(p.compare('běi','bèi',true).score,100);
assert.ok(p.compare('běi','bǎi').score>p.compare('běi','bān').score);
assert.equal(p.parse('jū').final,'ü');
assert.equal(p.parse('liú').final,'iou');
assert.equal(p.parse('yún').final,'ün');
assert.equal(p.best(['háng','xíng'],['xíng']).score,100);
element('ignore-tones').checked=true;
element('ignore-tones').listeners.change();
assert.equal(element('tone-control').hidden,false);
element('characters-tab').listeners.click();
assert.equal(element('words-panel').hidden,true);
assert.equal(element('characters-tab').attrs['aria-pressed'],'true');
element('words-tab').listeners.click();
assert.equal(element('words-panel').hidden,false);
document.click({target:{closest(selector){return selector==='[data-word-family]'?{dataset:{wordFamily:'他'}}:null;}}});
assert.equal(window.explored,'他');
// Overview includes each allowed card entry once and never generated components.
element('overview-tab').listeners.click();
assert.equal(element('overview-tab').attrs['aria-pressed'],'true');
assert.equal(element('overview-panel').hidden,false);
assert.equal(element('words-panel').hidden,true);
assert.equal(element('characters-panel').hidden,true);
assert.equal(element('footer').hidden,true);
const wall=element('overview-grid').html;
const entries=[...wall.matchAll(/lang="zh">([^<]+)<\/span>/g)].map(m=>m[1]);
const expected=window.HANZI_DATA.nodes.filter(n=>!n.component).map(n=>n.id);
assert.deepEqual(entries.slice().sort(),Array.from(expected).sort());
assert.equal(new Set(entries).size,entries.length);
assert.doesNotMatch(wall,/class="meaning"|class="hint"|shared card/);
const css=readFileSync(path.join(root,'style.css'),'utf8');
assert.match(css,/\.overview-pinyin\{[^}]*visibility:hidden/);
assert.match(css,/\.overview-word:hover \.overview-pinyin,\.overview-word:focus \.overview-pinyin\{visibility:visible/);
for(const tab of ['words','characters','sound']) {
  element(tab+'-tab').listeners.click();
  assert.equal(element('overview-panel').hidden,true);
  assert.equal(element('overview-tab').attrs['aria-pressed'],'false');
  assert.equal(element('footer').hidden,false);
}
// Every collection character must exclude itself before limiting/ranking results.
change('character-mode','shape');
for (const tab of ['characters', 'sound']) {
  element(tab+'-tab').listeners.click();
  for (const id of Object.keys(window.HANZI_DATA.characterInfo)) {
    select(id);
    const results = [...element('character-results').html.matchAll(/data-character="([^"]+)"/g)].map(m=>m[1]);
    assert.ok(!results.includes(id), `${tab}: ${id} must not appear among its own neighbors`);
    assert.ok(results.length<=6);
    if(results.length) assert.match(element('character-results').html,/class="shape-score">\d+\.\d<\/span>/);
  }
}
// Overview shuffles on load, filters all decks, and persists alternating marks.
const overviewEntries=()=>[...element('overview-grid').html.matchAll(/data-overview-word="([^"]+)"/g)].map(m=>m[1]);
assert.equal(shuffleCalls,expected.length-1);
const initialOrder=overviewEntries();
const deck=window.HANZI_DATA.nodes.find(n=>!n.component && n.decks.length).decks[0];
assert.match(element('overview-deck').html,/All decks/);
change('overview-deck',deck);
const deckEntries=expected.filter(id=>window.HANZI_DATA.nodes.find(n=>n.id===id).decks.some(d=>d===deck||d.startsWith(deck+'::')));
assert.deepEqual(overviewEntries().slice().sort(),Array.from(deckEntries).sort());
assert.deepEqual(overviewEntries(),initialOrder.filter(id=>deckEntries.includes(id)));
const id=overviewEntries()[0];
const badge={textContent:''};
const button={dataset:{overviewWord:id},attrs:{},querySelector(){return badge;},setAttribute(k,v){this.attrs[k]=v;}};
const clickWord=()=>element('overview-grid').listeners.click({target:{closest(){return button;}}});
clickWord();
assert.equal(badge.textContent,'✅');
assert.equal(button.attrs['aria-label'],`${id}: Checked`);
clickWord();
assert.equal(badge.textContent,'❌');
assert.equal(button.attrs['aria-label'],`${id}: Needs review`);
clickWord();
assert.equal(badge.textContent,'✅');
assert.equal(JSON.parse(savedStorage.get('hanzi-overview-marks'))[id],'check');
change('overview-deck','');
assert.deepEqual(overviewEntries(),initialOrder);
assert.ok(element('overview-grid').html.includes(`aria-label="${id}: Checked"`));
// Re-run the module as a page reload with a different deterministic random value.
randomValue=.999999;
vm.runInContext(readFileSync(path.join(root,'characters.js'),'utf8'), context);
assert.notDeepEqual(overviewEntries(),initialOrder);
assert.deepEqual(overviewEntries().slice().sort(),Array.from(expected).sort());
assert.ok(element('overview-grid').html.includes(`aria-label="${id}: Checked"`));
clickWord();
assert.equal(badge.textContent,'❌');
// Storage can be unavailable or malformed without disabling the word wall.
localStorage.getItem=()=>'{bad json';
localStorage.setItem=()=>{throw new Error('Storage blocked');};
vm.runInContext(readFileSync(path.join(root,'characters.js'),'utf8'), context);
assert.equal(overviewEntries().length,expected.length);
clickWord();
assert.equal(badge.textContent,'✅');
console.log('Character filtering, scores, tabs, overview shuffle, deck filters, saved marks, and word navigation passed.');
