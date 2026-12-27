# Datasheet — AmharicEval dev set (v0.1)

AmharicEval v0.1 comprises 160 planned tasks in total: 20 public development
tasks and 140 held-out test tasks that are not yet public.

## Motivation

AmharicEval measures how well AI models actually understand Amharic:
translation (ትርጉም), short QA (ጥያቄና መልስ), summarization (ማጠቃለያ),
proverbs (ምሳሌያዊ አነጋገሮች), everyday reasoning (አመክንዮ), instruction
following (መመሪያ መከተል), and code-switching (የቋንቋ መቀላቀል). The dev set
exists so anyone can inspect task format and scoring before any rankings
are published.

## Composition

- 20 public development tasks in `dev.jsonl`, one JSON object per line:
  `{id, category, difficulty, register, prompt, gold, acceptable_answers,
  checks, source, license}`.
- Categories: translation (3), QA (3), summarization (3), proverbs (3),
  reasoning (3), instruction (3), code-switching (2).
- Difficulty labels: easy / medium / hard, calibrated to a native-speaker
  student baseline.
- Register tags: neutral, formal-polite, proverb, transliterated,
  code-switched.
- All tasks were written fresh for this dataset; names and numbers are
  invented. Traditional proverbs are shared cultural heritage; prompts and
  gold explanations are original, and each proverb task records its source.
- The 140 held-out tasks are not public. Their gold answers will never be
  committed to the public repository; a hash and date are planned to be
  published instead (not yet done).

## Collection and review

- Authored by a native Amharic speaker (Grade 11 student, Motta, Ethiopia).
- v0.1 dev tasks have had single-author review plus an internal audit pass
  (wording, register, spelling, difficulty). Planned QC for v1: two native
  reviewers per task, a third adjudicating disagreements, agreement
  reported, register/dialect tagged, proverb sources recorded.

## Uses

- Intended: evaluating and comparing LLM Amharic understanding; error
  analysis; teaching.
- Not intended: ranking models from the 20 dev tasks alone; training on
  held-out tasks; claiming state of the art.

## Distribution and license

- Original task wording and gold answers: CC BY 4.0 (see `../LICENSE-DATA`).
- Scoring/site code: MIT (see `../LICENSE`).
- Versioned releases; see `../CHANGELOG.md`.

## Maintenance

Maintained by Ananya Derjew Zewudie. Corrections and new task proposals are
welcome via issues/pull requests once public; see `../CONTRIBUTING.md`.
