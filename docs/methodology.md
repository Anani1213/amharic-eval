# Methodology

AmharicEval v0.1 comprises 160 planned tasks in total: 20 public development
tasks and 140 held-out test tasks that are not yet public.

## Design principles

- Tasks are written fresh in Amharic, not translated from English, to measure
  native understanding rather than translationese.
- One prompt format for every model. Zero-shot is the main setting; few-shot,
  if used, is reported separately. Amharic-prompt and English-prompt runs are
  never mixed in one score.
- Category scores are reported first; any composite will use weights fixed
  before headline runs (pre-registration is planned, not yet done).
- Every reported score includes sample size (n) and a 95% confidence
  interval. Overlapping intervals are treated as ties, not ranks.

## Scoring (v0.1 automated, implemented)

Implemented in `eval/scorers.py`, standard library only:

- **Exact match** — NFC-normalized, punctuation/case-insensitive, and
  homophone-folded (ሀ/ሐ/ኀ, ሰ/ሠ, ጸ/ፀ, አ/ዐ) equality against the gold answer
  or any listed acceptable answer. Used for short QA, MCQ, and instruction
  content.
- **Numeric match** — parses the final number in the answer: Arabic digits
  with decimals and negatives (`2.5` ≠ `25`, `-5` ≠ `5`), an optional ብር
  (birr) suffix, Amharic number words (ሁለት ነጥብ አምስት), and Ethiopic
  numerals (፯, ፲፮). Used for reasoning.
- **Character n-gram F1** — mean character n-gram F1 (n = 1..4) with a
  length/copy penalty. This is an overlap signal only; it is **not**
  chrF/chrF++ and is never reported as such. Used as the primary automatic
  signal for translation, summarization, proverbs, and code-switching in
  the pilot.
- **Format checks** — each task may declare strict programmatic checks
  (exact repetition, exact sorted sequence, Amharic-only script, MCQ
  letter, sentence limit). Failing checks scale the task score and are
  counted separately as format failures.
- **Confidence intervals** — Wilson interval for binary scores,
  deterministic bootstrap (seed fixed) for continuous scores, both at 95%.

## Model runners (implemented, not yet used for headline runs)

`eval/providers.py` (standard library only) runs prompts through
OpenRouter, HuggingFace Inference, Google Gemini, or Groq. API keys are
read only from environment variables and are never printed, logged, or
written to results. Temperature defaults to 0; failed calls retry with
exponential backoff; every call records provider, requested and returned
model ID, date, latency, attempt count, and raw output. A dry-run/mock
mode exercises the whole pipeline with no network and no key. As of this
writing the adapters are unit-tested against mocked transports only —
no headline run has been executed through them yet, and provider model
IDs/limits still need verification on the day of any real run.

## Scoring (rubric: judge automation implemented, human evaluation planned)

- Open generation: blind pairwise comparison plus rubric by two native
  raters, a third adjudicating; Cohen's kappa reported; raters calibrated
  on gold examples. Not yet run.
- Rubric (0–4 anchored): accuracy 35, fluency/grammar/fidel 20, instruction
  following 15, culture/context 15, completeness 10, safety 5. A critical
  error caps the score (implemented cap: weighted total at most 40/100).
- Translation rubric: adequacy 40, fluency 30, terminology 15,
  register/culture 15. Not implemented.
- An LLM judge may pre-screen only, from a different model family than the
  one evaluated; it never replaces human judgment for headline scores.
  The automation for this pre-screen is implemented in `eval/judge.py`:
  one fixed judge prompt, structured-JSON verdict parsing with a regex
  fallback and explicit parse failures (never an invented score), and
  human-override files that always win over the judge, with the original
  verdict kept for audit. No judge run on real model output has been
  published yet, and judge–human agreement is unmeasured.
- Full chrF++ and BLEU for translation are planned for v1.

## Contamination control (checker implemented, held-out process planned)

- Headline scores will come from the held-out set; public benchmarks are
  sanity checks only.
- Only the 20 dev tasks are public. Held-out gold answers will stay out of
  the repository; a dataset hash and date are planned to be published before
  headline runs so the held-out set can be verified later. This has not
  happened yet.
- A canary string is planned for held-out releases to detect training
  contamination. It is not yet embedded in any release. The checker for
  it is implemented: `eval/contamination.py` flags exact duplicates,
  near duplicates, and word n-gram overlap of model outputs or proposed
  prompts against the dev set, an optional held-out set, and a supplied
  canary. Reports contain counts and opaque reference ids only, never
  reference text, so checking against held-out material cannot leak it.
  Surface overlap only — absence of flags does not prove a model never
  saw paraphrased material.
- Tasks use fresh names and numbers.

## Reproducibility

Implemented: every `eval/run_eval.py` run emits a `manifest.json`
(relocatable with `--manifest`, skippable with `--no-manifest`, and
embedded in the `--json` summary) recording the dataset hash and size,
predictions hash, scorer and eval-engine versions, SHA-256 hashes of
the eval code files (no git checkout required), the run config
(provider, exact model ID, temperature — never any API key), and UTC
and EAT timestamps. Provider runs additionally save per-call records
with raw outputs, latency, failures, and retries.

Still planned: repeating a subset 3× to estimate variance, publishing
the held-out dataset hash before headline runs, and fixing the full
headline protocol (changes will go in the changelog). No headline run
has been executed yet — v0.1 publishes format and scoring, and the
engine above is tested infrastructure, not results.

## Leaderboard (planned)

The site in `site/` is a pilot placeholder. The planned leaderboard shows
rank, score as a percentage with a score bar, category filters, and
version/date/n/CI on every row, with error examples and an Amharic/English
toggle. No rankings exist yet.
