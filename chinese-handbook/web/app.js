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

function highlightQuote(content, body, highlights) {
  const match = body?.match(/Selected text:[ \t]*\r?\n((?:>[^\r\n]*(?:\r?\n|$))+)/);
  if (!match) return;
  const quote = match[1].trimEnd().split(/\r?\n/).map(line => line.replace(/^> ?/, '')).join('\n');
  if (!quote) return;

  const walker = document.createTreeWalker(content, NodeFilter.SHOW_TEXT);
  const nodes = [];
  let full = '';
  while (walker.nextNode()) {
    const node = walker.currentNode;
    nodes.push({node, start: full.length});
    full += node.data;
  }
  const start = full.indexOf(quote);
  if (start < 0 || full.indexOf(quote, start + 1) >= 0) return;
  const end = start + quote.length;
  const first = nodes.find(({node, start: offset}) => offset <= start && start < offset + node.length);
  const last = nodes.find(({node, start: offset}) => offset < end && end <= offset + node.length);
  if (!first || !last) return;
  const range = document.createRange();
  range.setStart(first.node, start - first.start);
  range.setEnd(last.node, end - last.start);
  highlights.add(range);
}

async function loadFeedback() {
  const response = await fetch(`https://api.github.com/repos/${repo}/issues?state=open&per_page=100`);
  if (!response.ok) throw new Error('GitHub Issues request failed');
  const issues = (await response.json()).filter(issue => !issue.pull_request);
  const highlights = window.Highlight && CSS.highlights ? new Highlight() : null;
  for (const chapter of chapters) {
    const keys = [chapter.dataset.chapter];
    if (chapter === chapters[0]) keys.push('index.html');
    const relevant = issues.filter(issue => keys.some(key => issue.title === `Handbook: ${key}`));
    if (!relevant.length) continue;
    const list = chapter.querySelector('.reviews');
    chapter.querySelector('.review-count').textContent =
      relevant.length === 1 ? '1 open suggestion' : `${relevant.length} open suggestions`;
    for (const issue of relevant) {
      const review = document.createElement('div');
      review.className = 'review';
      const link = document.createElement('a');
      link.href = issue.html_url;
      link.textContent = `#${issue.number} · @${issue.user.login}`;
      const body = document.createElement('p');
      body.textContent = issue.body || '';
      review.append(link, body);
      list.append(review);
      if (highlights) highlightQuote(chapter.querySelector('.chapter-content'), issue.body, highlights);
    }
    chapter.querySelector('.feedback').hidden = false;
  }
  if (highlights) CSS.highlights.set('reader-feedback', highlights);
}

loadFeedback().catch(() => {
  // The chapter stays readable and readers can still submit a new suggestion.
});
