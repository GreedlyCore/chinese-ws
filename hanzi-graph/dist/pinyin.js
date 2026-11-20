'use strict';
// Transparent first-version pronunciation heuristic; not an acoustic model.
window.PinyinSimilarity = (() => {
  function distance(a, b) {
    a = Array.from(a); b = Array.from(b);
    let row = Array.from({length:b.length+1}, (_,i) => i);
    a.forEach((x,i) => {
      const next = [i+1];
      b.forEach((y,j) => next.push(Math.min(next[j]+1, row[j+1]+1, row[j]+Number(x!==y))));
      row = next;
    });
    return row[b.length];
  }
  function parse(reading) {
    let text = reading.toLowerCase().replace(/u:|v/g,'ü').normalize('NFD');
    let tone = Number(text.match(/[1-5]$/)?.[0] || 5);
    for (const [mark,value] of [['\u0304',1],['\u0301',2],['\u030c',3],['\u0300',4]]) {
      if (text.includes(mark)) tone=value;
      text=text.replaceAll(mark,'');
    }
    text=text.normalize('NFC').replace(/[1-5]$/,'');
    if(!/^[a-zü]+$/.test(text)) return null;
    // Restore contracted/glide spellings before comparing finals.
    if(text.startsWith('y')) {
      const rest=text.slice(1);
      text=rest.startsWith('u')?'ü'+rest.slice(1):rest.startsWith('i')?rest:'i'+rest;
    } else if(text.startsWith('w')) {
      const rest=text.slice(1); text=rest.startsWith('u')?rest:'u'+rest;
    }
    const initial=text.match(/^(zh|ch|sh|[bpmfdtnlgkhjqxrzcs])/ )?.[0] || '';
    let final=text.slice(initial.length);
    if(['j','q','x'].includes(initial) && final.startsWith('u')) final='ü'+final.slice(1);
    if(final==='iu') final='iou';
    if(final==='ui') final='uei';
    if(final==='un') final='uen';
    return {initial,final,tone,reading};
  }
  const neighbors = new Set(['b:p','d:t','g:k','j:q','ch:zh','c:z','s:sh','z:zh','c:ch','l:n','f:h']);
  function initialDistance(a,b) {
    if(a===b) return 0;
    return neighbors.has([a,b].sort().join(':')) ? 0.35 : 1;
  }
  function compare(a,b,ignoreTones=false) {
    const x=parse(a),y=parse(b);
    if(!x||!y) return null;
    const di=initialDistance(x.initial,y.initial);
    const df=distance(x.final,y.final)/Math.max(x.final.length,y.final.length,1);
    const dt=Number(x.tone!==y.tone);
    const score=100*(1-(.35*di+.50*df+(ignoreTones?0:.15*dt))/(ignoreTones?.85:1));
    return {score:Math.max(0,score),a:x,b:y};
  }
  function best(readingsA, readingsB, ignoreTones=false) {
    let result=null;
    for(const a of readingsA) for(const b of readingsB) {
      const match=compare(a,b,ignoreTones);
      if(match && (!result || match.score>result.score)) result=match;
    }
    return result;
  }
  return {distance,parse,compare,best};
})();
