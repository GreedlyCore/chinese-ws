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

function addPracticeResponses() {
  // Include the prompt in each key so edits never attach an old answer to a new task.
  function promptHash(text) {
    let hash = 2166136261;
    for (const character of text.normalize('NFC').replace(/\s+/g, ' ').trim()) {
      hash = Math.imul(hash ^ character.codePointAt(0), 16777619);
    }
    return (hash >>> 0).toString(16);
  }

  function addResponse(after, identity, prompt, labelText) {
    const id = `response-${identity}`;
    const key = `handbook-response:v1:${identity}:${promptHash(prompt)}`;
    const container = document.createElement('div');
    container.className = 'practice-response';
    const label = document.createElement('label');
    label.htmlFor = id;
    label.textContent = labelText;
    const field = document.createElement('textarea');
    field.id = id;
    field.rows = 3;
    field.spellcheck = false;
    field.setAttribute('aria-describedby', `${id}-status`);
    const status = document.createElement('p');
    status.id = `${id}-status`;
    status.setAttribute('role', 'status');
    status.textContent = 'Saved automatically in this browser. Answers stay on this device.';
    try {
      const saved = localStorage.getItem(key);
      if (saved !== null) field.value = saved;
    } catch {
      status.textContent = 'Browser storage is unavailable. Copy your answer before leaving this page.';
    }
    field.addEventListener('input', () => {
      try {
        if (field.value) localStorage.setItem(key, field.value);
        else localStorage.removeItem(key);
        status.textContent = 'Saved in this browser. Answers stay on this device.';
      } catch {
        status.textContent = 'Could not save your answer. Copy it before leaving this page.';
      }
    });
    container.append(label, field, status);
    after.insertAdjacentElement(after.matches('li') ? 'beforeend' : 'afterend', container);
  }

  for (const chapter of chapters) {
    const content = chapter.querySelector('.chapter-content');
    for (const heading of content.querySelectorAll(':scope > h2')) {
      const title = heading.textContent.replace(/^\s*[\d.]+\s*/, '').trim();
      const exerciseSection = title === 'Practice Quiz' || title === 'Lesson Exercises';
      const examplesSection = title === 'Combined Examples';
      if (!exerciseSection && !examplesSection) continue;
      let subsection = heading.id;
      let itemNumber = 0;
      for (let block = heading.nextElementSibling; block && !block.matches('h1, h2'); block = block.nextElementSibling) {
        if (block.matches('h3')) {
          subsection = block.id;
          itemNumber = 0;
        }
        if (block.matches('ol')) {
          for (const item of block.children) {
            if (!item.matches('li')) continue;
            itemNumber += 1;
            const prompt = examplesSection
              ? [...item.querySelectorAll('p')].find(p => p.textContent.trim().startsWith('Your turn:'))
              : item;
            if (prompt) addResponse(item, `${subsection}-${itemNumber}`, prompt.textContent,
              examplesSection ? `Your response — exchange ${itemNumber}` : `Your answer — question ${itemNumber}`);
          }
        } else if (exerciseSection && block.matches('p') && /^\d+\.\s/.test(block.querySelector(':scope > strong')?.textContent || '')) {
          // Chapters 3 and 4 use separate paragraphs for each numbered quiz question.
          let last = block;
          let prompt = block.textContent;
          while (last.nextElementSibling && !last.nextElementSibling.matches('h1, h2, h3') &&
                 !/^\d+\.\s/.test(last.nextElementSibling.querySelector(':scope > strong')?.textContent || '')) {
            last = last.nextElementSibling;
            prompt += ` ${last.textContent}`;
          }
          itemNumber += 1;
          addResponse(last, `${subsection}-${itemNumber}`, prompt, `Your answer — question ${itemNumber}`);
        }
      }
    }
  }
}

addPracticeResponses();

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
  const anchor = selection?.anchorNode?.parentElement;
  const chapter = anchor?.closest('.practice-response') ? null : anchor?.closest('.chapter-content');
  const quote = selection?.toString().trim();
  selected = quote && chapter?.contains(selection.focusNode)
    ? {quote, chapter: chapter.closest('.chapter'), range: selection.getRangeAt(0).cloneRange()} : null;
  selectionButton.hidden = !selected;
});

document.querySelector('#suggest').addEventListener('pointerdown', event => event.preventDefault());
document.querySelector('#suggest').onclick = () => {
  if (!selected) return;
  draft = {...selected, selector: passageSelector(selected.chapter, selected.range)};
  document.querySelector('#review-quote').textContent = draft.quote;
  suggestion.value = '';
  dialog.showModal();
  suggestion.focus();
};
document.querySelector('#cancel-review').onclick = () => dialog.close();
document.querySelector('#review-form').onsubmit = event => {
  event.preventDefault();
  const page = new URL('./', location.href);
  page.hash = draft.selector.anchor;
  const metadata = JSON.stringify(draft.selector).replaceAll('-->', '--\\u003e');
  const url = new URL(`https://github.com/${repo}/issues/new`);
  url.searchParams.set('title', `Handbook: ${draft.chapter.dataset.chapter}`);
  url.searchParams.set('body', [
    `Handbook page: ${page.href}`, '', `<!-- handbook-passage ${metadata} -->`, '', 'Selected text:',
    ...draft.quote.split('\n').map(line => '> ' + line),
    '', 'Suggestion:', suggestion.value.trim(),
  ].join('\n'));
  location.assign(url);
};

const headingSelector = 'h1[id], h2[id], h3[id], h4[id], h5[id], h6[id]';
const mathSelector = 'math, .math, mjx-container';

function normalizeQuote(text) {
  return text.replace(/[\s✓×]/g, '');
}

function passageSelector(chapter, range) {
  const content = chapter.querySelector('.chapter-content');
  const before = document.createRange();
  before.selectNodeContents(content);
  before.setEnd(range.startContainer, range.startOffset);
  const after = document.createRange();
  after.selectNodeContents(content);
  after.setStart(range.endContainer, range.endOffset);
  const heading = [...content.querySelectorAll(headingSelector)]
    .findLast(element => before.comparePoint(element, 0) === 0);

  function contextText(part) {
    const copy = part.cloneContents();
    copy.querySelectorAll(`${mathSelector}, .practice-response`).forEach(element => element.remove());
    return normalizeQuote(copy.textContent);
  }

  return {
    anchor: heading?.id || chapter.id,
    prefix: contextText(before).slice(-48),
    suffix: contextText(after).slice(0, 48),
  };
}

const popup = document.querySelector('#suggestion-popup');
const suggestionsByMark = new WeakMap();
let activeMark;
let closeTimer;

function showSuggestion(mark) {
  clearTimeout(closeTimer);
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
      const jump = document.createElement('a');
      jump.href = '#suggestion-' + number;
      jump.textContent = 'Jump to passage';
      jump.addEventListener('click', hideSuggestion);
      card.append(byline, message, jump);
      return card;
    });
    popup.replaceChildren(...cards);
    popup.hidden = false;
    mark.setAttribute('aria-describedby', popup.id);
  }

}

function hideSuggestion() {
  clearTimeout(closeTimer);
  activeMark?.removeAttribute('aria-describedby');
  activeMark = null;
  popup.hidden = true;
}

function isInSuggestion(target) {
  return target instanceof Node && (activeMark?.contains(target) || popup.contains(target));
}

document.addEventListener('pointerover', event => {
  if (popup.contains(event.target)) clearTimeout(closeTimer);
  const mark = event.target.closest('.reader-highlight');
  if (mark && !dialog.open) showSuggestion(mark);
});
document.addEventListener('pointerout', event => {
  if (isInSuggestion(event.target) && !isInSuggestion(event.relatedTarget)) {
    clearTimeout(closeTimer);
    closeTimer = setTimeout(hideSuggestion, 600);
  }
});
document.addEventListener('pointerdown', event => {
  if (!isInSuggestion(event.target)) hideSuggestion();
});
document.addEventListener('focusin', event => {
  if (popup.contains(event.target)) clearTimeout(closeTimer);
  const mark = event.target.closest('.reader-highlight');
  if (!mark) return;
  showSuggestion(mark);
});
document.addEventListener('focusout', event => {
  if (isInSuggestion(event.target) && !isInSuggestion(event.relatedTarget)) hideSuggestion();
});
document.addEventListener('keydown', event => {
  if (event.key === 'Escape') hideSuggestion();
  if (event.key === 'Enter' && activeMark === event.target) popup.querySelector('a')?.focus();
});
window.addEventListener('scroll', event => {
  if (!popup.contains(event.target)) hideSuggestion();
}, true);
window.addEventListener('resize', hideSuggestion);

function parseSuggestion(issue) {
  const body = issue.body || '';
  const match = body.match(/^Selected text:[ \t]*\r?\n((?:>[^\r\n]*(?:\r?\n|$))+)/m);
  if (!match) return null;
  const quote = normalizeQuote(match[1].replace(/^> ?/gm, ''));
  if (!quote) return null;
  const rest = body.slice(match.index + match[0].length).trimStart();
  const comment = rest.replace(/^Suggestion:[ \t]*/i, '').trim();
  let selector;
  try {
    const metadata = body.match(/^<!-- handbook-passage (.+) -->$/m);
    if (metadata) {
      const {anchor, prefix, suffix} = JSON.parse(metadata[1]);
      if ([anchor, prefix, suffix].every(value => typeof value === 'string')) selector = {anchor, prefix, suffix};
    }
  } catch {
    // Issues with invalid metadata can still use a uniquely matching quote.
  }
  return {quote, comment, selector, number: issue.number, author: issue.user?.login || 'GitHub reader'};
}

function indexPassages(content) {
  const walker = document.createTreeWalker(content, NodeFilter.SHOW_TEXT);
  const entries = [];
  let text = '';
  while (walker.nextNode()) {
    const node = walker.currentNode;
    // A pasted quote can omit math glyphs and the raised example markers.
    if (node.parentElement.closest(`${mathSelector}, .practice-response`)) continue;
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

function locateQuote({quote, selector}, text, entries, content) {
  const matches = [];
  for (let start = text.indexOf(quote); start >= 0; start = text.indexOf(quote, start + 1)) {
    matches.push(start);
  }
  if (matches.length === 1) return matches[0];
  if (!selector || !matches.length) return -1;

  const headings = [...content.querySelectorAll(headingSelector)];
  const headingIndex = headings.findIndex(heading => heading.id === selector.anchor);
  const heading = headings[headingIndex];
  const nextHeading = headings[headingIndex + 1];
  const ranked = matches.map(start => {
    const entry = entries.find(({end}) => start < end);
    const end = start + quote.length;
    const follows = element => element === entry.node.parentElement ||
      (element.compareDocumentPosition(entry.node) & Node.DOCUMENT_POSITION_FOLLOWING);
    const insideSection = heading && follows(heading) && (!nextHeading || !follows(nextHeading));
    const samePrefix = selector.prefix && text.slice(0, start).endsWith(selector.prefix);
    const sameSuffix = selector.suffix && text.startsWith(selector.suffix, end);
    const contextMatches = Number(Boolean(samePrefix)) + Number(Boolean(sameSuffix));
    return {start, score: Number(Boolean(insideSection)) + 2 * contextMatches};
  }).sort((a, b) => b.score - a.score);
  return ranked[0].score > ranked[1].score ? ranked[0].start : -1;
}

function markSuggestions(content, suggestions) {
  const {text, entries} = indexPassages(content);
  for (const suggestion of suggestions) {
    const start = locateQuote(suggestion, text, entries, content);
    if (start < 0) continue;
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
      for (const suggestion of matching) {
        if (!focusable.has(suggestion.number)) {
          const anchor = document.createElement('span');
          anchor.id = 'suggestion-' + suggestion.number;
          anchor.className = 'suggestion-anchor';
          fragment.append(anchor);
          focusable.add(suggestion.number);
        }
      }
      suggestionsByMark.set(mark, matching);
      fragment.append(mark);
    }
    node.replaceWith(fragment);
  }
}

let feedbackVersion;
let feedbackCheckedAt = 0;
let refreshingFeedback = false;
let retryGitHubAt = 0;

async function fetchOpenSuggestions() {
  if (Date.now() >= retryGitHubAt) {
    try {
      const response = await fetch(`https://api.github.com/repos/${repo}/issues?state=open&per_page=100`, {
        cache: 'no-cache',
      });
      if (response.ok) return {checkedAt: Date.now(), issues: await response.json()};
      const reset = Number(response.headers.get('X-RateLimit-Reset')) * 1000;
      retryGitHubAt = Math.max(Date.now() + 120_000, reset);
    } catch {
      // Pages also serves a read-only copy of the open suggestions.
    }
  }
  const snapshot = await fetch('suggestions.json', {cache: 'no-cache'});
  if (!snapshot.ok) throw new Error('Suggestion snapshot unavailable');
  return snapshot.json();
}

async function loadFeedback() {
  const {issues: openIssues, checkedAt} = await fetchOpenSuggestions();
  if (checkedAt < feedbackCheckedAt) return;
  feedbackCheckedAt = checkedAt;
  const issues = openIssues.filter(issue => !issue.pull_request && issue.state === 'open');
  const version = JSON.stringify(issues.map(({number, title, body, user}) => [number, title, body, user?.login]));
  if (version === feedbackVersion) return;

  const previousTarget = document.getElementById(location.hash.slice(1));
  hideSuggestion();
  for (const chapter of chapters) {
    const titles = [`Handbook: ${chapter.dataset.chapter}`];
    if (chapter === chapters[0]) titles.push('Handbook: index.html');
    const suggestions = issues.filter(issue => titles.includes(issue.title)).map(parseSuggestion).filter(Boolean);
    const content = chapter.querySelector('.chapter-content');
    const marks = content.querySelectorAll('.reader-highlight');
    if (marks.length) {
      marks.forEach(mark => mark.replaceWith(...mark.childNodes));
      content.querySelectorAll('.suggestion-anchor').forEach(anchor => anchor.remove());
      content.normalize();
    }
    if (suggestions.length) markSuggestions(content, suggestions);
  }
  feedbackVersion = version;
  if (!previousTarget && /^#suggestion-\d+$/.test(location.hash)) {
    document.getElementById(location.hash.slice(1))?.scrollIntoView();
    updateChapterLink();
  }
}

async function refreshFeedback() {
  if (document.hidden || refreshingFeedback) return;
  refreshingFeedback = true;
  try {
    await loadFeedback();
  } catch {
    // Keep the last successful results during a temporary API failure.
  } finally {
    refreshingFeedback = false;
  }
}

document.addEventListener('visibilitychange', refreshFeedback);
window.addEventListener('pageshow', event => {
  if (event.persisted) refreshFeedback();
});
setInterval(refreshFeedback, 120_000);
refreshFeedback();
