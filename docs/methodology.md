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

## Scoring (planned human evaluation)

- Open generation: blind pairwise comparison plus rubric by two native
  raters, a third adjudicating; Cohen's kappa reported; raters calibrated
  on gold examples. Not yet run.
- Rubric (0–4 anchored): accuracy 35, fluency/grammar/fidel 20, instruction
  following 15, culture/context 15, completeness 10, safety 5. A critical
  error caps the score.
- Translation rubric: adequacy 40, fluency 30, terminology 15,
  register/culture 15.
- An LLM judge may pre-screen only, from a different model family than the
  one evaluated; it never replaces human judgment for headline scores.
- Full chrF++ and BLEU for translation are planned for v1.

## Contamination control (planned)

- Headline scores will come from the held-out set; public benchmarks are
  sanity checks only.
- Only the 20 dev tasks are public. Held-out gold answers will stay out of
  the repository; a dataset hash and date are planned to be published before
  headline runs so the held-out set can be verified later. This has not
  happened yet.
- A canary string is planned for held-out releases to detect training
  contamination. It is not yet in place.
- Tasks use fresh names and numbers.

## Reproducibility

Every headline run will record: dataset version and hash, full prompt,
temperature (0 for headline runs), date (EAT), provider, exact model ID,
raw outputs, scoring code version, failures and retries. A subset will be
repeated 3× to estimate variance. The protocol will be fixed before
headline runs; changes will go in the changelog. None of this has been
executed yet — v0.1 publishes format and scoring only.

## Leaderboard (planned)

The site in `site/` is a pilot placeholder. The planned leaderboard shows
rank, score as a percentage with a score bar, category filters, and
version/date/n/CI on every row, with error examples and an Amharic/English
toggle. No rankings exist yet.
