# Prompt for a new Chinese Grammar Handbook chapter

Write a new LaTeX chapter for `chinese-handbook/`. Read `chapter0-intro.tex` for the reader conventions and the current `chapter2.tex`, `chapter3.tex`, and `chapter4.tex`, plus `preamble.tex`, `main.tex`, `README.md`, and the relevant lesson transcripts in `sources/` before drafting. The user's latest edits in Chapters 2 and 3 are the main style reference; use Chapter 4 for lesson-specific layouts. Preserve the user's wording, organization, and omissions when editing an existing chapter. Do not restore material just because an older version or this prompt once included it.

Use the existing macros and environments. Add a new chapter to `main.tex` and update the README chapter list where appropriate. `main.tex` controls both editions' order and grouping. Put supplementary topics under Additional Material, starting with Festivals; keep source filenames and anchors stable when moving chapters. Build both editions with `python3 chinese-handbook/book.py build` from the workspace root and resolve errors.

Keep all work local until Anton has checked the updated offline PDF and webpage and explicitly approved publishing those changes. Do not push commits/tags or trigger deployments automatically. Use `book.py preview` for local review and `book.py publish --dry-run` to prepare publication. Only run `book.py publish --reviewed` after explicit approval of the current content.

## Teaching style and organization

- Write compact study notes in natural English. State the rule directly, show the pattern, then give examples. A short sentence can be enough; do not expand every point into a textbook paragraph.
- Give each paragraph one useful point. Separate a second rule or contrast into its own short paragraph or list item so the reader can find it quickly.
- Name headings after the Chinese construction or the question it answers: `不 + Adj vs. 不太 + Adj`, `Adj + 不 + Adj`, or `When Can 的 Be Omitted?`. Avoid elaborate category names when the pattern itself is clearer.
- Use a formula box for a pattern worth remembering. Center all text and mathematics inside every `formula` block in the PDF and webpage. Do not surround it with repeated labels such as “Structure”, “Affirmative structure”, and “Complete expression” when the heading already says what it is.
- Let examples demonstrate the rule. Use short comparisons such as 我很好 / 我身体很好, or a statement → question pair, rather than explaining every component again afterward.
- Keep explanations next to the examples they explain. Use a small table for parallel forms or contrasts, a short list for separate rules, and numbered examples for sentences that need pinyin and translation. Do not pack several independent rules into one dense paragraph or table cell.
- Do not repeat vocabulary glosses in prose. Keep translations when they clarify a sentence or a real difference in meaning. Do not require full pinyin and translation for every repeated fragment or review-table entry.
- Leave out generic learning promises, filler transitions, repeated conclusions, and commentary about what the chapter is about to teach. Keep necessary grammar qualifications, but do not add a warning to every example.
- Match the user's directness and brevity while keeping the English grammatical and the Mandarin natural. Do not copy accidental typos, broken references, or leftover conversion markup as style rules.

## Chapter contents

1. Start with a descriptive `\section` and a stable, unique label. For lesson chapters, include the lesson title in teal and put the Chinese–pinyin–English vocabulary table near the beginning. List names or related words separately only when useful.
2. Organize grammar into short subsections and subsubsections. Teach new rules where they belong; link to earlier grammar instead of reteaching it. Group small practical expressions and reminders under `Useful` when that matches the chapter.
3. Include suitable writing and speaking practice without blank writing space in the digital PDF. Put fixed answers and labelled sample responses in the book's final `answer-key.tex` appendix, with links from exercises. Under each answer-key heading, use \backtoexercise{exercise-label}{Practice Quiz} (or Lesson Exercises) to link back to the source section and its PDF page. Combined Examples should offer useful question-and-answer exchanges and “Your turn” prompts, retaining tone-colored pinyin and English. The webpage adds locally saved text-entry fields; do not put those controls into LaTeX. Do not force a grammar chapter's review structure onto short supplementary material.
4. A `Grammar at a Glance` table is a review aid, not a second explanation of the whole chapter. Include or retain it where useful, using short reminders and examples. Its row names describe the grammar; they need not copy subsection titles. Keep its content consistent with the edited chapter and do not reintroduce explanations the user removed.

## Grammar, examples, and visual conventions

- Use `MW` (plural `MWs`) for measure word(s) and `Adj` for adjective(s) in teaching prose, headings, tables, and patterns. These are defined in Chapter 0. Keep subject, verb, object, and noun written out in prose; existing formula notation may remain. Preserve labels and references when shortening visible headings.
- Teach word order, restrictions, and contrasts with familiar vocabulary. Check the available Anki vocabulary reference before adding optional examples with new words. Keep proper names useful to the context rather than repeating romanized names unnecessarily.
- Put time and action-location phrases before the verb where the construction requires it. Explain larger-to-smaller ordering for dates and addresses where relevant.
- Preserve real distinctions and exceptions. Do not turn a common preference into an absolute rule. Check uncertain claims against the lesson material and a reliable grammar reference.
- Use `\pysyl{tone}{syllable}` for tone-colored pinyin; tone 5 is neutral. Do not explain tone marks or stress already evident from the notation unless the pronunciation distinction needs explanation.
- Mark examples explicitly recommended or rejected with `\goodexample{汉字}` / `\badexample{汉字}`. These provide soft green/red Chinese text and compact ✅ / ❌ superscripts. Keep pinyin and English outside the wrappers. Use the wrappers instead of bold emphasis for these corrections.
- Show a corrected form first when teaching a correction. State the reason briefly and put separate correction pairs on separate source lines or in separate paragraphs. Use a `mistake` box when the warning deserves one. A cross means unsuitable for the stated context, not impossible in all contexts.
- Do not mark ordinary examples, neutral contrasts, or unresolved multiple-choice options as correct/incorrect. Correction tasks may mark the expression to fix; their answers use the corrected form.
- Use `note` for a useful qualification and `\exceptiontag` for an established exception, following the current book. Do not duplicate an exception under a new number.
- Do not add numbered “Table N: Examples” captions to ordinary example tables. Use informative column headings only where needed. Preserve the existing border style of each table; a borderless table is a local choice, not a global change.
- Keep source/page citations, provenance, OCR notes, and missing-source explanations in `sources/` or the README, outside the teaching prose. Do not invent answers for unavailable recordings or other missing material.

## Write .tex files for a human editor

The user edits and shortens the source after generation. Make sentences, examples, and table cells easy to find and change without untangling LaTeX.

- Put headings, labels, environment boundaries, `\item`, and layout commands on separate lines. Indent environment contents consistently with two spaces.
- Use blank lines between paragraphs, examples, and table rows. Keep each sentence on its own source line where practical; wrap long sentences at a phrase boundary, roughly 80–100 characters. Do not split a short Chinese expression or heading across lines.
- In tables, put each cell on its own source line, separate cells with `&`, and end the row with `\\`. Avoid a whole row of explanations and examples on one very long line.
- For a numbered example, put the Chinese, pinyin, and English on separate source lines. Wrap long pinyin at word boundaries without inserting spaces inside a word. Keep related lines together and leave a blank line before the next example.
- Prefer simple column specifications and the existing macros over Pandoc-style width arithmetic or extra helper macros. Do not emit empty `\noalign{}`, empty header/footer blocks, or stray `\\` rows left over from removing captions.
- Use normal paragraph breaks for separate thoughts; reserve `\\` for table rows and deliberate line breaks within an example. Add source comments only where they explain a non-obvious layout choice.
- Use readable, stable labels for new sections. Keep existing labels when titles change. If a section is moved, merged, or deleted, update references throughout the book to the appropriate surviving section. Never hard-code section numbers.

For example, keep a three-column row editable like this:

```tex
\tablehanzi{\textbf{我看书}}
  & \emph{\pysyl{3}{Wǒ} \pysyl{4}{kàn} \pysyl{1}{shū}}
  & I read books. \\
```

## Review before finishing

Read the chapter as study notes: remove repetition, excessive headings, and explanations the examples already make clear. Check that quizzes, answer keys, summary tables, and cross-references agree with the current text. Check for missing or duplicate labels across all chapter files.

Build both editions and inspect affected pages for overflow, clipped text, awkward page breaks, orphaned headings, centered formulas, and working chapter/answer links. Verify web response persistence when changing exercises or controls. Keep each Chinese example with its pinyin and translation; use `\Needspace` when needed. Preserve unrelated edits and do not reformat existing chapters wholesale unless requested. Report local review paths and stop before publication until explicitly approved.
