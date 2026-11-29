const repo = 'GreedlyCore/chinese-ws';
const chapters = [...document.querySelectorAll('.chapter')];
const theme = document.querySelector('#theme');

function updateTheme(dark) {
  document.documentElement.dataset.theme = dark ? 'dark' : '';
  theme.textContent = dark ? '☀ Light' : '☾ Night';
  theme.setAttribute('aria-pressed', String(dark));
}

updateTheme(document.documentElement.dataset.theme === 'dark');
theme.onclick = () => {
  const dark = document.documentElement.dataset.theme !== 'dark';
  updateTheme(dark);
  try { localStorage.setItem('hanzi-theme', dark ? 'dark' : 'light'); } catch {}
};

const fontSmaller = document.querySelector('#font-smaller');
const fontLarger = document.querySelector('#font-larger');
const fontSizeKey = 'handbook-text-size';
const fontSizeSteps = [75, 87.5, 100, 112.5, 125, 137.5, 150, 162.5, 175];
let fontSizeIndex = fontSizeSteps.indexOf(100);

try {
  const savedIndex = fontSizeSteps.indexOf(Number(localStorage.getItem(fontSizeKey)));
  if (savedIndex >= 0) fontSizeIndex = savedIndex;
} catch {}

function applyFontSize() {
  const size = fontSizeSteps[fontSizeIndex];
  document.documentElement.style.setProperty('--handbook-text-size', `${size}%`);
  fontSmaller.disabled = fontSizeIndex === 0;
  fontLarger.disabled = fontSizeIndex === fontSizeSteps.length - 1;
}

function changeFontSize(step) {
  fontSizeIndex += step;
  applyFontSize();
  try { localStorage.setItem(fontSizeKey, fontSizeSteps[fontSizeIndex]); } catch {}
}

fontSmaller.onclick = () => changeFontSize(-1);
fontLarger.onclick = () => changeFontSize(1);
applyFontSize();

function updateChapterLink() {
  const target = document.getElementById(location.hash.slice(1));
  const chapter = target?.closest('.chapter') || chapters[0];
  for (const link of document.querySelectorAll('aside nav a')) {
    if (link.hash === '#' + chapter?.id) link.setAttribute('aria-current', 'location');
    else link.removeAttribute('aria-current');
  }
}

window.addEventListener('hashchange', updateChapterLink);
updateChapterLink();

const selectionButton = document.querySelector('#selection');
const dialog = document.querySelector('#review-dialog');
const suggestion = document.querySelector('#review-text');
let selected;
let draft;

document.addEventListener('selectionchange', () => {
  if (dialog.open) return;
  const selection = window.getSelection();
  const chapter = selection?.anchorNode?.parentElement?.closest('.chapter-content');
  const quote = selection?.toString().trim();
  selected = quote && chapter?.contains(selection.focusNode)
    ? {quote, chapter: chapter.closest('.chapter')} : null;
  selectionButton.hidden = !selected;
});

document.querySelector('#suggest').addEventListener('pointerdown', event => event.preventDefault());
document.querySelector('#suggest').onclick = () => {
  if (!selected) return;
  draft = selected;
  document.querySelector('#review-quote').textContent = draft.quote;
  suggestion.value = '';
  dialog.showModal();
  suggestion.focus();
};
document.querySelector('#cancel-review').onclick = () => dialog.close();
document.querySelector('#review-form').onsubmit = event => {
  event.preventDefault();
  const page = new URL('./#' + draft.chapter.id, location.href);
  const url = new URL(`https://github.com/${repo}/issues/new`);
  url.searchParams.set('title', `Handbook: ${draft.chapter.dataset.chapter}`);
  url.searchParams.set('body', [
    `Handbook page: ${page.href}`, '', 'Selected text:',
    ...draft.quote.split('\n').map(line => '> ' + line),
    '', 'Suggestion:', suggestion.value.trim(),
  ].join('\n'));
  location.assign(url);
};

const popup = document.querySelector('#suggestion-popup');
const suggestionsByMark = new WeakMap();
let activeMark;

function showSuggestion(mark, x, y) {
  if (activeMark !== mark) {
    activeMark?.removeAttribute('aria-describedby');
    activeMark = mark;
    const cards = suggestionsByMark.get(mark).map(({author, number, comment}) => {
      const card = document.createElement('div');
      card.className = 'suggestion-card';
      const byline = document.createElement('div');
      byline.className = 'suggestion-byline';
      byline.textContent = `@${author} · #${number}`;
      const message = document.createElement('p');
      message.textContent = comment || 'No comment was added.';
      card.append(byline, message);
      return card;
    });
    popup.replaceChildren(...cards);
    popup.hidden = false;
    mark.setAttribute('aria-describedby', popup.id);
  }

  const gap = 14;
  const {width, height} = popup.getBoundingClientRect();
  const right = x + gap + width <= window.innerWidth - gap;
  const left = right ? x + gap : x - gap - width;
  const top = Math.min(y - 16, window.innerHeight - gap - height);
  popup.style.left = `${Math.max(gap, left)}px`;
  popup.style.top = `${Math.max(gap, top)}px`;
}

function hideSuggestion() {
  activeMark?.removeAttribute('aria-describedby');
  activeMark = null;
  popup.hidden = true;
}

document.addEventListener('pointerover', event => {
  const mark = event.target.closest('.reader-highlight');
  if (mark && !dialog.open) showSuggestion(mark, event.clientX, event.clientY);
});
document.addEventListener('pointerout', event => {
  if (activeMark?.contains(event.target) && !activeMark.contains(event.relatedTarget)) {
    hideSuggestion();
  }
});
document.addEventListener('pointerdown', hideSuggestion);
document.addEventListener('focusin', event => {
  const mark = event.target.closest('.reader-highlight');
  if (!mark) return;
  const {right, top} = mark.getBoundingClientRect();
  showSuggestion(mark, right, top);
});
document.addEventListener('focusout', event => {
  if (event.target === activeMark) hideSuggestion();
});
document.addEventListener('keydown', event => {
  if (event.key === 'Escape') hideSuggestion();
});
window.addEventListener('scroll', hideSuggestion, true);
window.addEventListener('resize', hideSuggestion);

function parseSuggestion(issue) {
  const body = issue.body || '';
  const match = body.match(/^Selected text:[ \t]*\r?\n((?:>[^\r\n]*(?:\r?\n|$))+)/m);
  if (!match) return null;
  const quote = match[1].replace(/^> ?/gm, '').replace(/[\s✓×]/g, '');
  if (!quote) return null;
  const rest = body.slice(match.index + match[0].length).trimStart();
  const comment = rest.replace(/^Suggestion:[ \t]*/i, '').trim();
  return {quote, comment, number: issue.number, author: issue.user?.login || 'GitHub reader'};
}

function indexPassages(content) {
  const walker = document.createTreeWalker(content, NodeFilter.SHOW_TEXT);
  const entries = [];
  let text = '';
  while (walker.nextNode()) {
    const node = walker.currentNode;
    // A pasted quote can omit math glyphs and the raised example markers.
    if (node.parentElement.closest('.math, mjx-container')) continue;
    const offsets = [];
    const start = text.length;
    for (const match of node.data.matchAll(/[^\s✓×]/g)) {
      offsets.push(match.index);
      text += match[0];
    }
    if (offsets.length) entries.push({node, offsets, start, end: text.length, spans: []});
  }
  return {text, entries};
}

function markSuggestions(content, suggestions) {
  const {text, entries} = indexPassages(content);
  for (const suggestion of suggestions) {
    const start = text.indexOf(suggestion.quote);
    if (start < 0 || text.indexOf(suggestion.quote, start + 1) >= 0) continue;
    const end = start + suggestion.quote.length;

    for (const entry of entries) {
      if (entry.end <= start) continue;
      if (entry.start >= end) break;
      entry.spans.push({
        start: start < entry.start ? 0 : entry.offsets[start - entry.start],
        end: end > entry.end ? entry.node.length : entry.offsets[end - entry.start - 1] + 1,
        suggestion,
      });
    }
  }

  const focusable = new Set();
  for (const {node, spans} of entries) {
    if (!spans.length) continue;
    const boundaries = [...new Set([0, node.length, ...spans.flatMap(span => [span.start, span.end])])]
      .sort((a, b) => a - b);
    const fragment = document.createDocumentFragment();
    for (let i = 1; i < boundaries.length; i++) {
      const start = boundaries[i - 1];
      const end = boundaries[i];
      const part = node.data.slice(start, end);
      const matching = spans.filter(span => span.start <= start && span.end >= end)
        .map(span => span.suggestion);

      if (!matching.length || !part.trim()) {
        fragment.append(part);
        continue;
      }

      const mark = document.createElement('mark');
      mark.className = 'reader-highlight';
      mark.textContent = part;
      if (matching.some(suggestion => !focusable.has(suggestion.number))) mark.tabIndex = 0;
      for (const suggestion of matching) focusable.add(suggestion.number);
      suggestionsByMark.set(mark, matching);
      fragment.append(mark);
    }
    node.replaceWith(fragment);
  }
}

async function loadFeedback() {
  const response = await fetch(`https://api.github.com/repos/${repo}/issues?state=open&per_page=100`);
  if (!response.ok) throw new Error('GitHub Issues request failed');
  const issues = (await response.json()).filter(issue => !issue.pull_request);

  for (const chapter of chapters) {
    const titles = [`Handbook: ${chapter.dataset.chapter}`];
    if (chapter === chapters[0]) titles.push('Handbook: index.html');
    const suggestions = issues.filter(issue => titles.includes(issue.title)).map(parseSuggestion).filter(Boolean);
    if (suggestions.length) markSuggestions(chapter.querySelector('.chapter-content'), suggestions);
  }
}

loadFeedback().catch(() => {
  // Readers can still submit corrections if existing suggestions cannot load.
});
