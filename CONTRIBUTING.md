# Contributing to AmharicEval

Thank you for helping measure how well AI actually understands Amharic.

AmharicEval v0.1 comprises 160 planned tasks in total: 20 public development
tasks and 140 held-out test tasks that are not yet public.

## Propose a task

Open an issue or pull request with one JSON object per task:

```json
{"id": "qa-004", "category": "qa", "difficulty": "easy",
 "register": "neutral", "prompt": "...", "gold": "...",
 "acceptable_answers": [], "checks": [],
 "source": "Original task written for AmharicEval.",
 "license": "CC-BY-4.0"}
```

Rules:

- Write tasks fresh in Amharic. Do not copy text from websites, books, or
  other benchmarks, and do not translate English benchmark items.
- Traditional proverbs (ምሳሌያዊ አነጋገሮች) are welcome; record the source and
  write the explanation yourself.
- Include acceptable answers for legitimate spelling/register variants.
  Homophone spellings (ሀ/ሐ/ኀ, ሰ/ሠ, ጸ/ፀ) are folded automatically.
- One clear correct answer. If a task is ambiguous, it will be rejected.
- Tag difficulty honestly (easy / medium / hard) and register
  (neutral / formal-polite / informal / proverb / transliterated /
  code-switched).

## Fix wording or scoring

Small, focused pull requests are best. Explain the linguistic reason for
wording changes. Scoring changes need a regression test in `tests/`.

## Before submitting

```bash
python3 scripts/validate_data.py
python3 eval/run_eval.py --dry-run
python3 -m unittest discover -s tests -v
```

All three must pass. By contributing data you agree to license it under
CC BY 4.0; code contributions under MIT.
