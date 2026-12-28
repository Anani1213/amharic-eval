# Changelog

All notable changes to AmharicEval are recorded here.
Format follows Keep a Changelog; versions follow Semantic Versioning.

AmharicEval comprises 270 tasks in total: 20 public development tasks and
250 private held-out tasks (140 standard held-out + a separate 50-task
hard/expert tier + a separate 60-task differentiator tier) that are not public. The three private tiers are always
reported separately (see per-tier reporting below/in methodology).

## [Unreleased]

### Added (differentiator tier + Try-it demo, 2026-12-28)
- 60-task private differentiator tier (Ethiopian calendar, Geez numerals, Fidel script, transliteration, register transform, proverb completion (attested wordings only), and dialect identification), reported as its own
  tier. Totals are now 270 tasks = 20 public dev + 250 private
  (140 standard + 50 hard/expert + 60 differentiators). Wave-1 dev
  pilot results (n=20) are unchanged. Prior work credited:
  EthioNLP/EthioBenchmark, ProverbEval, Amharic-MMLU, AfroBench; not
  the first Amharic benchmark.
- Site Try-it demo quiz (interactive sample of task style; not a scored
  run).

### Fixed (dataset audit, 2026-12-27)
- All 5 critical audit findings fixed (gold agreement, unscorable
  instruction task replaced, two numeric acceptable answers that let a
  wrong number score correct, self-harm gold strengthened) plus major
  grammar fixes in golds/acceptable answers; scorer now parses
  traditional-spelling number words (ሠላሳ = 30) and fraction words
  (አንድ አራተኛ = 0.25), with regression tests (scorer 1.0.1).
- Proverb tasks record attestation URLs where found; one unattested
  wording replaced with an attested proverb.
- [Historical count, 2026-12-27 — superseded 2026-12-28 by the
  60-task differentiator tier; see Added below] Private set was then
  counted as 190 tasks: 140 standard held-out + 50 hard/expert tier
  (separate file, reported per tier); total was then 210 with the 20
  public dev tasks.

### Added
- Eval engine v2 (stdlib only, no new dependencies):
  - `eval/providers.py` — runner adapters for OpenRouter, HuggingFace
    Inference, Gemini and Groq (urllib; keys from environment only, never
    logged; temperature 0 default; retry with exponential backoff;
    dry-run/mock mode; per-call records with model id, provider, date,
    latency and raw output).
  - `eval/judge.py` — LLM-judge rubric automation (accuracy 35, fluency
    20, instruction 15, culture 15, completeness 10, safety 5; 0–4 per
    dimension; critical error caps the total at 40) with structured-JSON
    verdict parsing, regex fallback, explicit parse failures, and
    human-override files that win and are recorded. Pre-screen only.
  - `eval/contamination.py` — word n-gram overlap checks of outputs /
    prompts against the dev set, an optional held-out set and canary;
    reports contain counts and opaque ids only, never reference text.
  - Reproducibility manifest: every `run_eval.py` run emits
    `manifest.json` (dataset/predictions hashes, scorer and engine
    versions, git-less code-file hashes, config, UTC/EAT timestamps).
  - Unit tests for all new modules with mocked network (no real API
    calls in tests or CI).

### Added (wave-1 dev pilot, 2026-12-27)
- Wave-1 pilot results on the 20 public dev tasks only (2 models;
  unavailable/incomplete free models recorded as unavailable, not scored
  0), with raw outputs and run record in `results/WAVE1.md`. Pilot only —
  not a ranking.
- Difficulty ladder (easy → medium → hard → expert), per-tier reporting
  (dev / 140 standard / 50 hard-expert, never pooled silently), and the
  attested-proverb sourcing policy documented across README, docs,
  datasheet, site, launch drafts, and paper draft.

### Planned
- Second native-speaker review of the private set; dataset hash published
  before headline runs.
- Headline held-out runs on the 250 private tasks, reported per tier,
  with recorded model IDs, prompts, and raw outputs.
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
