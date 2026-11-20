# Lecture review and chapter provenance

Lessons 1–7 reviewed on November 9, 2026. Lesson 8 and the textbook photos
reviewed on November 11, 2026. Chapter 3 covers lesson 7; Chapter 4 covers
lesson 8 from both sources.

| Lecture | PDF pages reviewed | Main handbook use | Transcript |
|---|---:|---|---|
| 1 | 63 | Chapter 1: initials, finals, spelling, tones and tone changes | [Lesson 1](lesson1-page-by-page.md) |
| 2 | 29 | Chapter 2: adjective predicates, 吗/呢, 也/都 | [Lesson 2](lesson2-page-by-page.md) |
| 3 | 25 | Chapter 2: SVO, 什么 questions and everyday examples | [Lesson 3](lesson3-page-by-page.md) |
| 4 | 65 | Chapter 2: quantities, measure words and prices | [Lesson 4](lesson4-page-by-page.md) |
| 5 | 52 | Chapter 2: 在, 去, 哪儿, 请问 and 就在那儿 | [Lesson 5](lesson5-page-by-page.md) |
| 6 | 60 | Chapter 2: 是, 的, descriptions and introductions | [Lesson 6](lesson6-page-by-page.md) |
| 7 | 52 | Chapter 3: health, campus life and question patterns | [Lesson 7](lesson7-page-by-page.md) |
| 8 | 50 | Chapter 4: introductions, study, accommodation, and routines | [Lesson 8](lesson8-page-by-page.md) |
| **Total** | **396** | | |

Each PDF was read using embedded-text extraction plus visual OCR review of
every rendered page (lesson 8 was inspected in numbered contact sheets).
This is not output from an automated OCR engine.
The source files include SHA-256 hashes, original page text, and visual notes
where images, arrows, table structure, covered text, or errors affect interpretation.
Decorative text and incidental illustration/book-cover labels are excluded.
Repeated teaching examples remain in the transcripts; the chapter consolidates
them into explanations, tables, dialogues, and exercises.

## Chapter 3 coverage

| PDF pages | Material | Chapter section |
|---|---|---|
| 1–3, 17–18, 36–37, 46–47 | Title, dividers, numbered vocabulary | 3.1 |
| 4–14 | Health, study and grades; 最近, 比较, 非常 | 3.2–3.4, 3.8 |
| 15–16 | Degree expressions; subject–predicate predicate | 3.2–3.3 |
| 19–20 | 太…了 / 不太; dormitory questions | 3.3, 3.7–3.8 |
| 21–27 | 里, 有/没有, 空调, 同屋 and related vocabulary | 3.1, 3.5, 3.7–3.9 |
| 28–30 | 离, 远/近; dormitory dialogue | 3.6–3.8 |
| 31–35 | A-not-A questions and 12 transformations | 3.7, 3.9 |
| 38–45 | School, 多/很多, 挺…的, 怎么样, 不错 | 3.3–3.5, 3.8 |
| 48–50 | Appearance examples and television | 3.1–3.2, 3.5 |
| 51–52 | Exercise divider and closing slide; no additional questions | Transcript only |

The two diagrams are editable TikZ source inside `chapter3.tex` and compile
directly into vector graphics in the PDF. Comparison tables also show question
transformations and the difference between 有 and 在.

## Corrections and additions to existing chapters

- Added Chapter 1 spelling rules for y/w and ü (lesson 1, pp. 12–16), plus
  the omitted 一 tone-change explanation and four familiar examples (p. 25).
- Replaced peripheral negation-drill idioms with words from the lecture scope.
  Untranslated phonetic practice syllables remain sound drills, not vocabulary.
- Corrected Chapter 2 不厚 from *bù hòu* to *bú hòu* (lesson 6, p. 43).
- Qualified the simplified rule about bare adjective predicates: the exercise
  calls for neutral descriptions with 很; bare forms can occur in contrast.
- Added earlier-lesson explanations and examples for 吗/呢, question-word
  position, 两/二, classifiers and money, 在/去, and 也都 word order.
- Replaced inherited 昨天 examples (not in these PDFs or the available Anki
  fronts) with examples using existing words; the negation quiz now tests 没有.
- Fixed hard-coded cross-references and the title-page PDF anchor collision.

## Source cautions handled explicitly

- Lesson 2, p. 22: 他喝吗？ is a typo for 他渴吗？, confirmed by its pinyin,
  picture and answer.
- Lesson 5, p. 42: pinyin for 天安门 is misspelled in the source.
- Lesson 6, pp. 38–39: the prohibition of all bare adjective predicates is a
  beginner simplification, not an absolute grammar rule.
- Lesson 7, p. 15: the degree arrow is approximate, not a fixed ranking.
- Lesson 7, p. 29: the speech bubble omits 离; the main dialogue is correct.
- Lesson 7, p. 33: the heading “V + 没 + V” is broader than its examples,
  which all use 有没有. Chapter 3 explains those as possession/existence
  questions. A separate supplementary note covers V + 没 + V for events.
- Pinyin for unstressed syllables is normalized in the handbook (e.g. 头发,
  眼睛); source spellings remain visible in the transcripts. 马马虎虎 follows
  the source's marked-tone form; actual connected pronunciation may vary.

## Anki vocabulary boundary

[Anki vocabulary reference](anki-vocabulary-reference.md) records the fronts of
all 314 notes in the latest available complete Chinese export, with six notes
from later season/university snapshots (320 distinct exported IDs represented).
Nonstandard HTML fronts were decoded before checking vocabulary. These are
local November 8 exports; live AnkiConnect access was denied by the environment,
so current live completeness cannot be guaranteed. Anki data was read only.

New Chinese examples mainly reuse lecture vocabulary. A character-presence check
also found no new example characters outside the lecture/Anki scope; this check
is supplementary and does not prove word-level coverage. The existing grammar
term 定语 is explanatory metalanguage, not an added vocabulary exercise.

## Editorial review and requested grammar notes — November 9, 2026

Reread all three current chapters. Consolidated repeated explanatory boxes,
classifier lists, and examples; kept full lesson dialogues and practice questions.
Removed nine standalone examples duplicated in the Chapter 3 dialogues and
retained six Chapter 2 combined examples that cover different patterns.
Removed every “End of Chapter” closing line. Rebuilt `../build/main.pdf`.

The full explanation of 没 with actions now lives in Chapter 3, alongside
possession/existence; Chapter 2 keeps a short introduction and cross-reference.
Chapter 3 also explains nominal price questions with 是不是, removal of degree
expressions in direct Adj + 不 + Adj questions, and confirmation questions that
keep a degree expression. Added corresponding practice and answers.
All added Chinese examples reuse words already in the lecture/Anki scope;
no 昨天 or other new time vocabulary was introduced.

Matching amber tags identify each exception/special case and its examples:

| Tag | Exception or special case |
|---|---|
| E1 | Bare adjective predicates in a contrast |
| E2 | 极了 follows the adjective |
| E3 | Omission of 的 after pronouns in close relationships |
| E4 | 有 is negated with 没, giving 没有 and 有没有 |
| E5 | Insert 是不是 before a nominal price predicate |
| E6 | 是不是 can ask for confirmation of a whole degree-marked description |
| E7 | Use V + 没 + V to ask whether an event happened |

Supplementary grammar checks used these teaching sources:

- [ChinGram: A-not-A questions](https://chingram.upol.cz/grammar/interrogatives-a-not-a-question)
  and its [teacher's guide](https://chingram.upol.cz/grammar/interrogatives-a-not-a-question/teachers-guide-interrogatives-a-not-a-question):
  degree restrictions in the repeated adjective pattern, no final 吗, and
  不/没 choice in event questions.
- [ChinGram: 没/没有](https://chingram.upol.cz/grammar/the-negation-adverb-mei-%E6%B2%A1-%E6%B2%92%E3%80%81meiyou-%E6%B2%A1%E6%9C%89-%E6%B2%92%E6%9C%89-not):
  possession/existence versus action non-occurrence or non-completion.
- [ChinGram: confirmation questions](https://chingram.upol.cz/grammar/interrogatives-using-hao-ma-%E5%A5%BD%E5%90%97-keyi-ma-%E5%8F%AF%E4%BB%A5%E5%90%97-xing-ma-%E8%A1%8C%E5%90%97-zenmeyang-%E6%80%8E%E4%B9%88%E6%A0%B7-shi-bu-shi%E6%98%AF%E4%B8%8D%E6%98%AF):
  是不是 checks a statement and can occur inside a sentence.
- [Tokyo University of Foreign Studies: stating prices](https://www.coelang.tufs.ac.jp/mt/zh/gmod/contents/explanation/018.html)
  and [SNMandarin Level 1 coursebook](https://snmandarin.org/wp-content/uploads/2024/10/CourseBook-Level1-SNMandarin.pdf):
  nominal price predicates and 是不是 before a nominal predicate.

## Chapter 4 coverage — November 11, 2026

The [textbook transcript](textbook8-page-by-page.md) restores all eleven
photos to pp. 58–68 and records the filename mapping, rotation, source hashes,
Chinese text, exercise instructions and visual data. Page 58 is inferred;
59–68 are visible. [Upright reading copies](textbook8-pages/) are named by page.

| Slides | Textbook pages | Material | Chapter section |
|---|---|---|---|
| 3, 12, 22, 30, 46 | 58–59 | All 26 vocabulary entries, 贵 subentry, names | 4.1 |
| 4–10 | 60, 62 | 哪, nationality, 叫/姓, polite 贵姓 | 4.2, 4.8 |
| 12–18 | 60–61, 65–67 | 几/多少, 位, 教 with one or two objects | 4.3, 4.8 |
| 19–20, 25 | 65 | 在 + place before an action | 4.4 |
| 33–41 | 61–62, 65 | 跟…一起; going somewhere for a purpose | 4.5 |
| 22–28 | 61–62 | 住, room/building/phone labels, digit readings | 4.6, 4.8 |
| 30–41, 46–48 | 59, 61 | Daily time expressions, frequency, 做, sleep, 这儿 | 4.7, 4.8 |
| 10, 18, 28, 41 | 60–61 | Four shared dialogues, consolidated | 4.8 |
| 42–44 | 63–68 | Applied questions, word order, speaking tasks | 4.9 |
| 1–2, 11, 21, 29, 45, 49–50 | — | Title, dividers, closing; no additional tasks | Transcript only |

Earlier classifier theory (including 两/二), question-word position, 是,
有/没有, and adjective questions are referenced or applied without repeating
their full explanations. A check found no complete Chinese example sentences
in Chapter 4 duplicated from Chapters 1–3. New exercises necessarily reuse
this lesson's patterns; the four full source dialogues appear only once.
The earlier Anki boundary notes above describe Chapters 1–3; Chapter 4 adds
vocabulary directly from lesson 8 and glosses optional task vocabulary.

Source cautions and additions:

- Slide 13's rigid >10/<10 division is replaced with textbook p. 65's
  accurate statement: 几 normally expects a small number; 多少 can ask for any
  number. This is an expectation, not a guaranteed answer range.
- Textbook p. 62 supplies serial-verb purpose and code reading 一 → yāo,
  explanations not fully developed in the slides.
- 这儿 is normalized to the textbook's rhotic zhèr, rather than the slides'
  misleading zhè ér. 谁 is given as shuí with shéi noted as an alternative.
- The warning about prepositional phrases concerns placing 在/跟 before
  the actions they modify; 住在 is identified as a different structure.
- Basic classifiers on p. 67 remain in the source transcript rather than
  becoming another general classifier lesson. 位 is explained as new material.
- Both comprehensive speaking prompts on p. 68 are retained. The listening
  form is transcribed, but its four missing facts require the unavailable audio.

The matching exception tags continue the existing numbering:

| Tag | Special case |
|---|---|
| E8 | 贵姓 honors the person addressed; answer 我姓, not 我贵姓 |
| E9 | 一 may be read yāo in room and telephone codes |

## Practice quizzes and combined examples — November 12, 2026

Added Chapter 2-style Practice Quiz and Combined Examples sections to Chapters
3 and 4. The former Practice and Answer Key sections remain intact as Lesson
Exercises and Answer Key, with their original labels preserved. Each new quiz
has eight mixed tasks and a four-row paired answer table. Each Combined
Examples section has six original integrated examples with tone-colored
pinyin and English, using the chapter’s scope and earlier vocabulary.
Chapter 3 reviews descriptions, degree, existence/location, distance, questions,
and negation. Chapter 4 reviews introductions, quantities, teaching, location
of actions, companions/purpose, room codes, and routines. These are editorial
review material rather than additional lecture transcriptions.
