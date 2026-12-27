# Changelog

All notable changes to AmharicEval are recorded here.
Format follows Keep a Changelog; versions follow Semantic Versioning.

AmharicEval v0.1 comprises 160 planned tasks in total: 20 public development
tasks and 140 held-out test tasks that are not yet public.

## [Unreleased]

### Planned
- Held-out set (140 tasks) finalized; hash published before headline runs.
- First model results with recorded IDs, prompts, and raw outputs.
- Human rubric evaluation on a sample; chrF++/BLEU for translation.

## [0.1.0] - 2026-12-27

### Added
- 20 public dev tasks across 7 categories (translation, QA, summarization,
  proverbs, reasoning, instruction, code-switching) with register, source,
  license, acceptable answers, and declarative format checks per task.
- Scoring code (stdlib only): homophone-aware exact match, numeric final-
  answer parsing (decimals, negatives, birr suffix, Amharic number words,
  Ethiopic numerals), character n-gram F1 with copy penalty, strict format
  checks, Wilson/bootstrap 95% confidence intervals.
- `run_eval.py` with clean input validation and `--json` summary output.
- Dataset validator (schema, types, duplicates, NFC, check specs).
- Leaderboard site (pilot placeholder) with Amharic/English toggle,
  category filter, dark mode, and mobile layout.
- Methodology, limitations, datasheet, contributing guide, code of conduct.
- Dual licensing: code MIT (`LICENSE`), original data CC BY 4.0
  (`LICENSE-DATA`); `CITATION.cff` with literal author name.
