# Wave-1 run record — 2026-12-27

- Model: Muse Spark 1.3 (Meta), via Muse subagent, blind: prompts only, no gold answers, no tools/search.
- Date: 2026-12-27 ~13:55 EAT. Temperature: provider default (not exposed; NOT 0 — recorded honestly).
- Prompt format: each dev prompt verbatim, one JSONL prediction per task. Raw outputs: `muse-spark-1.3-predictions.jsonl`. Scores: `muse-spark-1.3-scores.json` from `eval/run_eval.py`.
- Overall automated: **0.883, 95% CI [0.792, 0.960], n=20**, format failures 0.
- External models: no API keys in environment; Pollinations anonymous daily limit and llm7 free quota were exhausted on the shared network, HuggingFace router returned nothing. Gemini/Qwen/GPT wave still pending keys/quota — not claimed.
- Rubric judge (open tasks, 0–4): judged by doom (Muse Spark — SAME family as evaluated model, so this is a pre-screen only per methodology, not human/native judgment). tr-001..003: 4,4,4; sum-001..003: 4,4,4; prov-001..002: 4,4; cs-001: 2 (ስኩል transliteration instead of ትምህርት ቤት, እንደት typo); cs-002: 4. Mean 3.82/4 (n=11). Native human rating still pending.
- Caveat: dev set is public and tiny; char-ngram F1 under-scores correct paraphrases (sum-003, prov-001/002). Not a ranking.

## Gemini 3.5 Flash-Lite — 2026-12-27
- Model: gemini-3.5-flash-lite (Google), via custom.gemini connector helper, temperature 0, prompts only verbatim, no gold. Two calls hit HTTP 429 and were retried successfully; all 20 predictions present.
- Overall automated: **0.529, 95% CI [0.350, 0.713], n=20**, format failures 2. Raw: `gemini-3.5-flash-lite-predictions.jsonl`; scores: `gemini-3.5-flash-lite-scores.json`.
- Categories: translation 0.275, qa 0.333, summarization 0.468, proverbs 0.361, reasoning 1.000, instruction 1.000, code-switching 0.133.
- Caveat: Gemini answered verbosely with explanations/markdown, which char-ngram F1 and exact-match heavily penalize even when content was correct (e.g. qa-001). Dev pilot only, not a ranking; native human rubric rating pending.

## OpenRouter free models — updated 2027-01-01

- Route: custom.openrouter connector helper, temperature 0, dev prompts verbatim only, no gold. 429s retried with backoff. Models that errored/unavailable are recorded as such, NOT scored 0.

- Honesty note: predictions for partial models span 2026-12-27 to 2027-01-01 (daily free quota ~50 calls; per-model 429s and timeouts also occurred, so models were run sequentially, closest-to-complete first, skipping stuck models). Two dev prompts (tr-002 wording, prov-003 distractors) were edited overnight 2026-12-27/28, so early predictions answered the earlier wording. Completed OpenRouter models were scored with scorer 1.2.0; the published Muse Spark/Gemini numbers used scorer 1.0.0 (see exploratory rescore below) — compare with that caveat. Dev pilot only, n=20, not a ranking.

- `prime-intellect/intellect-4:free` — incomplete/unavailable: 18/20 predictions. Errors: cs-002: HTTP 429; ins-001: HTTP 429; ins-003: HTTP 429; rea-002: HTTP 429; rea-003: HTTP 429. Not scored (unavailable ≠ 0).
- `~recursive/flint-latest:free` — **0.534**, 95% CI [0.368, 0.698], n=20, format failures 6, scorer 1.2.0 (note: Muse Spark/Gemini published numbers used scorer 1.0.0; see rescore note below). Raw: `flint-latest-free-predictions.jsonl`; scores: `flint-latest-free-scores.json`. Errors during run: ins-002: HTTP 429; ins-002: timeout; prov-003: timeout; sum-001: timeout; sum-002: HTTP 429; sum-002: timeout.
- `recursive/flint-v1.1:free` — incomplete/unavailable: 17/20 predictions. Errors: cs-001: timeout; ins-002: timeout; prov-001: HTTP 429; prov-003: timeout; rea-003: timeout; sum-001: timeout. Not scored (unavailable ≠ 0).
- `scaledown/toolcall:free` — incomplete/unavailable: 0/20 predictions. Errors: tr-001: HTTP 400; tr-002: HTTP 400; tr-003: HTTP 400. Not scored (unavailable ≠ 0).
- `liquid/lfm-3-1.7b:free` — **0.160**, 95% CI [0.015, 0.350], n=20, format failures 13, scorer 1.2.0 (note: Muse Spark/Gemini published numbers used scorer 1.0.0; see rescore note below). Raw: `lfm-3-1.7b-free-predictions.jsonl`; scores: `lfm-3-1.7b-free-scores.json`. Errors during run: none recorded.
- `particle-ai/particle-1:free` — **0.794**, 95% CI [0.660, 0.909], n=20, format failures 1, scorer 1.2.0 (note: Muse Spark/Gemini published numbers used scorer 1.0.0; see rescore note below). Raw: `particle-1-free-predictions.jsonl`; scores: `particle-1-free-scores.json`. Errors during run: cs-001: HTTP 429; ins-002: HTTP 429; prov-002: HTTP 429; rea-003: HTTP 429.
- `nvidia/nemotron-3.5-super-vl:free` — **0.586**, 95% CI [0.392, 0.773], n=20, format failures 6, scorer 1.2.0 (note: Muse Spark/Gemini published numbers used scorer 1.0.0; see rescore note below). Raw: `nemotron-3.5-super-vl-free-predictions.jsonl`; scores: `nemotron-3.5-super-vl-free-scores.json`. Errors during run: none recorded.
- `~z-ai/glm-latest:free` — incomplete/unavailable: 2/20 predictions. Errors: qa-002: HTTP 429; qa-003: HTTP 429; sum-001: HTTP 429; tr-001: HTTP 429; tr-002: HTTP 429; tr-003: HTTP 429. Not scored (unavailable ≠ 0).
- `z-ai/glm-5.3:free` — incomplete/unavailable: 18/20 predictions. Errors: cs-001: HTTP 429; cs-002: HTTP 429; ins-003: HTTP 429; qa-001: HTTP 429; sum-002: HTTP 429; tr-001: HTTP 429. Not scored (unavailable ≠ 0).
- `nvidia/nemotron-3.5-lightning:free` — **0.146**, 95% CI [0.024, 0.293], n=20, format failures 11, scorer 1.2.0 (note: Muse Spark/Gemini published numbers used scorer 1.0.0; see rescore note below). Raw: `nemotron-3.5-lightning-free-predictions.jsonl`; scores: `nemotron-3.5-lightning-free-scores.json`. Errors during run: ins-002: timeout.
- `nvidia/nemotron-3-ultra-550b-a55b:free` — **0.686**, 95% CI [0.524, 0.839], n=20, format failures 3, scorer 1.2.0 (note: Muse Spark/Gemini published numbers used scorer 1.0.0; see rescore note below). Raw: `nemotron-3-ultra-550b-a55b-free-predictions.jsonl`; scores: `nemotron-3-ultra-550b-a55b-free-scores.json`. Errors during run: ins-002: HTTP 502.
- `nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free` — incomplete/unavailable: 19/20 predictions. Errors: ins-001: timeout; prov-001: HTTP 429; prov-001: timeout; prov-002: HTTP 429; prov-002: timeout; qa-003: timeout. Not scored (unavailable ≠ 0).
- `google/gemma-4-26b-a4b-it:free` — incomplete/unavailable: 4/20 predictions. Errors: qa-002: HTTP 429; qa-003: HTTP 429; sum-001: HTTP 429. Not scored (unavailable ≠ 0).
- `google/gemma-4-31b-it:free` — incomplete/unavailable: 0/20 predictions. Errors: tr-001: HTTP 429; tr-002: HTTP 429; tr-003: HTTP 429. Not scored (unavailable ≠ 0).

## Scoring-fairness rescore — EXPLORATORY, 2026-12-27 (scorer 1.1.0)

Published wave-1 numbers above are unchanged and remain the record.
This note only reports what the same saved predictions score under
later scorers, so nothing is silently rescored:

- Scorer 1.1.0 (containment/extraction credit for verbose-but-correct
  answers, anti-gaming guards; raw exact/char-F1 still reported):
  Gemini 3.5 Flash-Lite **0.703, 95% CI [0.538, 0.853], n=20 (dev
  tier)**, format failures 2. Largest repairs: qa-001/qa-002
  0.000 -> 1.000 (correct sentences, previously exact-match 0),
  tr-001 0.472 -> 1.000, tr-002 0.103 -> 0.707 (numbered alternatives
  capped), tr-003 0.250 -> 0.750 (explicit alternative capped),
  cs-001 0.178 -> 0.750, prov-001/002 0.032/0.050 -> 0.169/0.137
  (verbose paraphrase still well below concise answers).
- Muse Spark 1.3 under scorer 1.1.0: **0.833, 95% CI
  [0.705, 0.935], n=20 (dev tier)** — concise answers are unaffected
  by the fairness change, as intended.
- Honesty note: the published scores files predate the scorer-1.0.1
  audit fixes. Under 1.0.1 (before the fairness change) the same
  predictions already scored Gemini 0.480 and Muse 0.833, mainly
  because prov-003 (wrong answer "A", gold "C") had been scored 1.000
  in the published files and correctly scores 0.000 from 1.0.1 on.
  So: published 0.529 / 0.883; scorer 1.0.1: 0.480 / 0.833;
  scorer 1.1.0 exploratory: 0.703 / 0.833. Dev pilot only, n=20,
  not a ranking; native human rubric rating still pending.
