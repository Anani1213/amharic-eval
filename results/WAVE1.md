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
