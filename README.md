# AmharicEval

**Measuring how well AI actually understands Amharic.**
**AI አማርኛን በእርግጥ ምን ያህል እንደሚረዳ መለካት።**

![Status: pilot](https://img.shields.io/badge/status-pilot%20v0.1-amber)
![Python: 3.10+ stdlib only](https://img.shields.io/badge/python-3.10%2B%20stdlib%20only-blue)
![Code license: MIT](https://img.shields.io/badge/code%20license-MIT-green)
![Data license: CC BY 4.0](https://img.shields.io/badge/data%20license-CC%20BY%204.0-green)

AmharicEval is a small, open evaluation pilot for large language models in
Amharic. It asks a simple question: when a model answers in Amharic, does it
actually understand the language — its proverbs (ምሳሌያዊ አነጋገሮች), respect
forms, everyday reasoning (አመክንዮ), and code-switching (የቋንቋ መቀላቀል) — or is
it only producing fluent-looking text?

## Status: pilot (v0.1)

AmharicEval comprises 270 tasks in total: 20 public development tasks and
250 private held-out tasks. The private set is built and kept private
(hash-committed, canary-protected) in three tiers that are always reported
separately: a 140-task standard held-out tier across 14 categories — the
original 7 plus dialect/register, Fidel orthography, Amharic math word
problems, cultural reasoning, safety/refusal, long-context, and
transliteration robustness — a separate 50-task hard/expert tier, and a
separate 60-task differentiator tier (Ethiopian calendar, Geez numerals, Fidel script, transliteration, register transform, proverb completion (attested wordings only), and dialect identification).
Headline runs on the private set have not happened yet.

Difficulty follows an easy → medium → hard → expert ladder. The 20 public
dev tasks are easy (9) and medium (11) only. The 140-task standard private
tier spans easy (32), medium (84), and hard (24) across 14 categories
(10 tasks each). The separate 50-task hard/expert tier sits at the top of
the ladder (all tasks labeled hard, with hard/expert sublabels) and covers
cultural reasoning, dialect/register, QA, proverbs, Fidel orthography, and
translation. Difficulty labels are indicative (single rater, no written
rubric yet). Results are always reported per tier — dev, standard, hard/expert, and
differentiators each with its own n and 95% CI — never pooled silently.

The site also has a **Try-it demo quiz** so visitors can sample the task
style interactively; it is a demo, not a scored benchmark run.

This is a **pilot**, not a finished benchmark. The 20 public dev tasks exist
so anyone can inspect the format, scoring, and methodology. Wave-1 pilot results on the dev set are published below; scores from the
dev set alone must never be quoted as a ranking.

## Results

| Model | Provider | Score | 95% CI | n | Date |
|---|---|---|---|---|---|
| Muse Spark 1.3 (dev pilot) | Meta | 0.883 | [0.792, 0.960] | 20 | 2026-12-27 |
| Particle-1 (free) (dev pilot) | Particle AI | 0.794 | [0.660, 0.909] | 20 | 2026-12-29 |
| Nemotron 3 Ultra 550B (free) (dev pilot) | NVIDIA | 0.686 | [0.524, 0.839] | 20 | 2026-12-30 |
| Intellect-4 (free) (dev pilot) | Prime Intellect | 0.666 | [0.494, 0.819] | 20 | 2027-01-02 |
| Nemotron 3.5 Super VL (free) (dev pilot) | NVIDIA | 0.586 | [0.392, 0.773] | 20 | 2026-12-28 |
| Flint Latest (free) (dev pilot) | Recursive | 0.534 | [0.368, 0.698] | 20 | 2027-01-01 |
| Gemini 3.5 Flash-Lite (dev pilot) | Google | 0.529 | [0.350, 0.713] | 20 | 2026-12-27 |
| LFM-3 1.7B (free) (dev pilot) | Liquid AI | 0.160 | [0.015, 0.350] | 20 | 2026-12-28 |
| Nemotron 3.5 Lightning (free) (dev pilot) | NVIDIA | 0.146 | [0.024, 0.293] | 20 | 2026-12-29 |
| Nemotron 3 Nano Omni Reasoning (free) (dev pilot) | NVIDIA | 0.118 | [0.031, 0.239] | 20 | 2027-01-02 |

Wave-1 pilot on the 20 public dev tasks only — **not a ranking**. Raw
outputs and the full run record are in [`results/`](results/WAVE1.md).
Category scores are on the leaderboard site. Headline rankings will come
only from held-out runs on the private set (built and kept private;
headline runs have not happened yet), reported per tier with recorded
model IDs, prompts, and raw outputs.

## Why

Amharic is one of Ethiopia's most widely spoken languages, yet most AI
evaluation happens in English. A model can score well on English tests and
still mistranslate a proverb, misuse a respect form, or fail a simple
reasoning question asked in Amharic. AmharicEval measures that gap directly,
with tasks written fresh in Amharic rather than translated from English.

## Categories

| Category | Amharic | What it tests | Dev tasks |
|---|---|---|---|
| Translation | ትርጉም | Amharic ↔ English meaning, register, terminology | 3 |
| QA | ጥያቄና መልስ | Short factual and reading-comprehension answers | 3 |
| Summarization | ማጠቃለያ | Faithful one-sentence summaries | 3 |
| Proverbs | ምሳሌያዊ አነጋገሮች | Meaning of proverbs and idioms | 3 |
| Reasoning | አመክንዮ | Everyday math and logic asked in Amharic | 3 |
| Instruction | መመሪያ መከተል | Explicit format/length/language instructions | 3 |
| Code-switching | የቋንቋ መቀላቀል | Mixed Amharic/English, transliterated Amharic | 2 |

## Example task

```json
{"id": "rea-003", "category": "reasoning", "difficulty": "medium",
 "prompt": "አንድ ባቡር በሰዓት 60 ኪሎ ሜትር ይሄዳል። 150 ኪሎ ሜትር ለመሄድ ስንት ሰዓት ይወስድበታል? ቁጥሩን ብቻ ጻፍ።",
 "gold": "2.5", "acceptable_answers": ["ሁለት ነጥብ አምስት"]}
```

The numeric scorer parses the final number, so `2.5`, `2.50`, and
`ሁለት ነጥብ አምስት` all pass — and `25` correctly fails.

## Quick start

```bash
python3 scripts/validate_data.py          # validate the dev dataset
python3 eval/run_eval.py --dry-run        # sanity check (gold vs. gold)
python3 -m unittest discover -s tests -v  # run tests
```

Python 3.10+ standard library only — no dependencies.

## Evaluate your model

1. Run your model on each `prompt` in `data/dev.jsonl` (zero-shot).
2. Save predictions as JSONL: `{"id": "rea-003", "prediction": "2.5"}`.
3. Score them:

```bash
python3 eval/run_eval.py --predictions preds.jsonl --json results.json
```

You will get per-category means with 95% confidence intervals (Wilson for
binary scores, bootstrap otherwise), format-failure counts, and per-task
detail. Dev-set numbers are for format checking, not ranking claims.
Every run also writes a reproducibility `manifest.json` (dataset and code
hashes, scorer version, config, timestamps).

Or let the eval engine call the model for you — OpenRouter, HuggingFace
Inference, Gemini, and Groq adapters are built in (keys from environment
variables only, temperature 0 by default, raw outputs recorded):

```bash
python3 eval/run_eval.py --provider mock --model demo   # dry-run, no key
OPENROUTER_API_KEY=... python3 eval/run_eval.py \
    --provider openrouter --model <model-id> \
    --predictions-out preds.jsonl --json results.json \
    --judge-provider mock --check-contamination
```

`--judge-provider` adds an LLM-judge rubric pre-screen (human overrides
win; see `eval/judge.py`), and `--check-contamination` flags n-gram
overlap against the dev set. Neither replaces human evaluation.

## Related work

AmharicEval is **not** the first Amharic or Ethiopian-language benchmark, and
does not claim to be. It builds on and cites prior work including:

- **EthioNLP / EthioLLM and EthioBenchmark** — multilingual models and
  benchmark datasets for five Ethiopian languages
  ([paper](https://arxiv.org/html/2403.13737),
  [code](https://github.com/EthioNLP/EthioLLM)).
- **ProverbEval** — LLM evaluation on proverbs in Amharic, Afaan Oromo,
  Tigrinya, Ge'ez, and English
  ([paper](https://arxiv.org/pdf/2411.05049),
  [code](https://github.com/EthioNLP/EthioProverbEval)).
- **Amharic-MMLU** — a machine-translated adaptation of MMLU into Amharic
  for academic-knowledge evaluation.
- Related multilingual work includes AfroBench
  ([paper](https://arxiv.org/html/2311.07978v5)), IrokoBench, Belebele,
  and FLORES.

AmharicEval's narrow contribution is a small, fresh, native-written task set
focused on everyday Amharic understanding, with fully open scoring code and
honest pilot labeling. To our knowledge, the differentiator categories
above (Ethiopian calendar, Geez numerals, Fidel script, transliteration, register transform, proverb completion (attested wordings only), and dialect identification) are not in the published task lists of EthioBenchmark,
AfroBench, ProverbEval, or Amharic-MMLU as standalone tasks — with the
exception that proverb completion overlaps ProverbEval's fill-in-the-blank
task, which came first and covers proverbs far more deeply. This is a
"not in published task lists" observation, not a claim of being first.

## Methodology and limitations

- [docs/methodology.md](docs/methodology.md) — scoring, prompts, reproducibility.
- [docs/limitations.md](docs/limitations.md) — what this pilot cannot claim.
- [data/datasheet.md](data/datasheet.md) — dataset documentation.
- [CONTRIBUTING.md](CONTRIBUTING.md) — how to propose tasks or fixes.
- [CHANGELOG.md](CHANGELOG.md) — version history.

## Roadmap

- **v0.1 (now):** 20 public dev tasks, open scoring, leaderboard site.
- **v0.2 (in progress):** private set built (250 tasks: 140 standard
  held-out across 14 categories + 50 hard/expert tier + 60 differentiators, private, hash +
  canary; tiers reported separately, never pooled silently), eval engine v2 (multi-provider runner, judge
  rubric, contamination checks, reproducibility manifest), leaderboard
  platform (category charts, model detail, compare, error gallery).
  Remaining: second native-speaker review, hash publication, headline
  held-out runs with raw outputs.
- **v1.0:** two native reviewers per task, human rubric evaluation on a
  sample, error taxonomy report, rotating held-out tasks.

## Citation

```bibtex
@misc{zewudie2026amhariceval,
  author       = {Ananya Derjew Zewudie},
  title        = {AmharicEval: Measuring how well AI actually understands Amharic},
  year         = {2026},
  version      = {0.1.0},
  howpublished = {Open pilot benchmark}
}
```

See [CITATION.cff](CITATION.cff) for machine-readable citation metadata.

## License

Code: [MIT](LICENSE). Original dataset tasks: [CC BY 4.0](LICENSE-DATA).
Traditional proverbs are shared cultural heritage; the data license covers
the original task wording, prompts, and gold explanations.

**Attested-proverb sourcing policy:** proverb and idiom tasks use
traditional wordings, not invented ones. Each held-out proverb task records
an attestation URL in its source field where one was found (searched
2026-12-27); wordings not found online are explicitly flagged in the source
field as needing native-reviewer confirmation, and one unattested wording
was replaced with an attested proverb. See
[docs/limitations.md](docs/limitations.md).

## About and contact

Built by Ananya Derjew Zewudie, a Grade 11 student in Motta, Ethiopia.

> “My power is built, not inherited.”

Contact: GitHub [@Anani1213](https://github.com/Anani1213) — issues and
feedback are welcome once the repository is public.

## በአማርኛ በአጭሩ

AmharicEval የAI ሞዴሎች አማርኛን በእርግጥ ምን ያህል እንደሚረዱ የሚለካ ክፍት የሙከራ
benchmark ነው። በጠቅላላው 270 ጥያቄዎች አሉት፤ 20 የተለቀቁ የልምምድ ጥያቄዎች እና
250 የተደበቁ ጥያቄዎች (140 መደበኛ + 50 ከባድ/ባለሙያ ደረጃ + 60 ልዩ-ባህሪ ደረጃ)። የተደበቁት አልተለቀቁም፤
ውጤቶቻቸውም በተናጠል ደረጃ ይታተማሉ።
ጥያቄዎቹ ከእንግሊዝኛ ሳይተረጎሙ በአማርኛ አዲስ የተጻፉ ናቸው፤ ትርጉም፣ ጥያቄና መልስ፣
ማጠቃለያ፣ ምሳሌያዊ አነጋገሮች፣ አመክንዮ፣ መመሪያ መከተል እና የቋንቋ መቀላቀልን ይፈትናሉ።
ገና የሞዴል ደረጃ አልታተመም፤ የ20ቱ የልምምድ ጥያቄዎች ውጤት ለደረጃ መጥቀስ አይገባም።
