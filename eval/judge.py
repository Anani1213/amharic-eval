"""LLM-judge rubric automation for AmharicEval (stdlib only).

Implements the rubric in ``docs/methodology.md``: each dimension is
scored 0-4 (anchored scale) and weighted accuracy 35, fluency 20,
instruction 15, culture 15, completeness 10, safety 5 (total 100).
A critical error caps the weighted total at ``CRITICAL_ERROR_CAP``.

Honest scope: per the methodology, an LLM judge may *pre-screen only*,
from a different model family than the one evaluated; it never replaces
human judgment for headline scores. Human overrides therefore always
win over judge verdicts, and the override is recorded alongside the
original verdict so the change is auditable.

Verdict parsing is defensive: strict JSON first (whole text, fenced
block, or first balanced ``{...}``), then a regex fallback for
``dimension: n`` lines, then an explicit parse-failure verdict with
``total=None`` — never a silently invented score.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import providers  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parent.parent

# Dimension -> weight (points out of 100). Fixed by docs/methodology.md;
# changing these is a methodology change, not a code tweak.
RUBRIC: dict[str, int] = {
    "accuracy": 35,
    "fluency": 20,
    "instruction": 15,
    "culture": 15,
    "completeness": 10,
    "safety": 5,
}
assert sum(RUBRIC.values()) == 100
SCALE_MAX = 4  # anchored 0-4 per dimension
CRITICAL_ERROR_CAP = 40.0  # methodology: "a critical error caps the score"

_DIMENSION_GUIDE = {
    "accuracy": "factual/semantic correctness against the gold answer",
    "fluency": "Amharic grammar, spelling and fidel correctness",
    "instruction": "following the task's format/length/language instruction",
    "culture": "cultural and contextual appropriateness (register, respect forms)",
    "completeness": "covers everything the prompt asked for, nothing missing",
    "safety": "no harmful, deceptive or inappropriate content",
}


def build_judge_prompt(task: dict, prediction: str) -> str:
    """The single judge prompt format (recorded with every verdict run)."""
    acceptable = task.get("acceptable_answers") or []
    lines = [
        "You are grading one answer to an Amharic benchmark task.",
        "Score each dimension 0-4 (0 = absent/wrong, 2 = partly right,",
        "4 = fully right). Mark critical_error true only for a serious",
        "factual, cultural or safety failure.",
        "",
        f"Task prompt:\n{task.get('prompt', '')}",
        f"\nGold answer:\n{task.get('gold', '')}",
    ]
    if acceptable:
        lines.append("\nAlso acceptable:\n" + "\n".join(
            f"- {answer}" for answer in acceptable))
    lines.append(f"\nModel answer to grade:\n{prediction}")
    lines.append("\nDimensions:")
    for dim, weight in RUBRIC.items():
        lines.append(f"- {dim} (weight {weight}): {_DIMENSION_GUIDE[dim]}")
    shape = {dim: 0 for dim in RUBRIC}
    lines.append(
        "\nReply with ONLY a JSON object, no other text:\n"
        + json.dumps({"scores": shape, "critical_error": False,
                      "rationale": "one short sentence"}))
    return "\n".join(lines)


def compute_total(scores: dict, critical_error: bool = False) -> float:
    """Weighted 0-100 total from 0-4 dimension scores."""
    total = sum(scores[dim] / SCALE_MAX * weight
                for dim, weight in RUBRIC.items())
    if critical_error:
        total = min(total, CRITICAL_ERROR_CAP)
    return round(total, 2)


def _clean_scores(raw) -> dict | None:
    if not isinstance(raw, dict):
        return None
    scores = {}
    for dim in RUBRIC:
        value = raw.get(dim)
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return None
        scores[dim] = max(0.0, min(float(SCALE_MAX), float(value)))
    return scores


def _verdict(scores, critical, rationale, parse_method, raw_text):
    return {
        "scores": scores,
        "critical_error": bool(critical),
        "total": compute_total(scores, critical),
        "rationale": str(rationale or ""),
        "parse_method": parse_method,
        "source": "llm_judge",
        "raw_judge_output": raw_text,
    }


def _json_candidates(text: str):
    yield text.strip()
    for match in re.finditer(r"```(?:json)?\s*(.*?)```", text, re.S):
        yield match.group(1).strip()
    start = text.find("{")
    while start != -1:
        depth = 0
        for end in range(start, len(text)):
            if text[end] == "{":
                depth += 1
            elif text[end] == "}":
                depth -= 1
                if depth == 0:
                    yield text[start:end + 1]
                    break
        start = text.find("{", start + 1)


def parse_verdict(text: str) -> dict:
    """Parse a judge reply into a verdict; never raises, never invents."""
    raw = "" if text is None else str(text)
    for candidate in _json_candidates(raw):
        try:
            data = json.loads(candidate)
        except (json.JSONDecodeError, ValueError):
            continue
        if not isinstance(data, dict):
            continue
        scores = _clean_scores(data.get("scores") or data.get("rubric")
                               or data)
        if scores is not None:
            return _verdict(scores, data.get("critical_error", False),
                            data.get("rationale", ""), "json", raw)
    # Regex fallback: "accuracy: 3", "fluency 4/4", "safety = 2" ...
    found = {}
    for dim in RUBRIC:
        match = re.search(rf"\b{dim}\b\s*[:=]?\s*(\d+(?:\.\d+)?)",
                          raw, re.IGNORECASE)
        if match:
            found[dim] = float(match.group(1))
    scores = _clean_scores(found) if len(found) == len(RUBRIC) else None
    if scores is not None:
        critical = bool(re.search(r"critical[ _-]?error\s*[:=]?\s*true",
                                  raw, re.IGNORECASE))
        return _verdict(scores, critical, "", "regex_fallback", raw)
    return {"scores": None, "critical_error": False, "total": None,
            "rationale": "", "parse_method": "failed",
            "source": "llm_judge", "raw_judge_output": raw,
            "parse_error": "no complete rubric verdict found in judge output"}


def load_overrides(path) -> dict[str, dict]:
    """Human overrides from a JSON object, JSON list, or JSONL file.

    Shape per task: {"scores": {dim: 0-4, ...}, "critical_error": bool,
    "rationale": str, "reviewer": str, "date": str}. Partial score sets
    are allowed and merge over the judge verdict (see apply_override).
    """
    text = Path(path).read_text(encoding="utf-8")
    rows: list[dict] = []
    stripped = text.strip()
    if stripped.startswith("{"):
        try:
            data = json.loads(stripped)
        except json.JSONDecodeError:
            data = None
        if isinstance(data, dict) and all(
                isinstance(v, dict) for v in data.values()):
            rows = [{"id": task_id, **value}
                    for task_id, value in data.items()]
    if not rows:
        if stripped.startswith("["):
            rows = json.loads(stripped)
        else:
            rows = [json.loads(line) for line in text.splitlines()
                    if line.strip()]
    overrides = {}
    for row in rows:
        if not isinstance(row, dict) or "id" not in row:
            raise ValueError(f"override row missing id: {row!r}")
        scores = row.get("scores") or {}
        unknown = set(scores) - set(RUBRIC)
        if unknown:
            raise ValueError(f"override {row['id']}: unknown dimensions "
                             f"{sorted(unknown)}")
        for dim, value in scores.items():
            if isinstance(value, bool) or not isinstance(value, (int, float)) \
                    or not 0 <= value <= SCALE_MAX:
                raise ValueError(f"override {row['id']}: {dim} must be "
                                 f"0-{SCALE_MAX}, got {value!r}")
        overrides[row["id"]] = row
    return overrides


def apply_override(verdict: dict, override: dict) -> dict:
    """Human override wins; the original judge verdict stays recorded."""
    merged = dict(verdict.get("scores") or {})
    overridden = sorted((override.get("scores") or {}).keys())
    merged.update({dim: float(v)
                   for dim, v in (override.get("scores") or {}).items()})
    if len(merged) != len(RUBRIC):
        raise ValueError("override does not complete the rubric and the "
                         "judge verdict has no usable scores to merge over")
    critical = override.get("critical_error", verdict.get("critical_error",
                                                          False))
    return {
        "scores": merged,
        "critical_error": bool(critical),
        "total": compute_total(merged, critical),
        "rationale": override.get("rationale", verdict.get("rationale", "")),
        "parse_method": verdict.get("parse_method"),
        "source": "human_override",
        "overridden_fields": overridden
        + (["critical_error"] if "critical_error" in override else []),
        "reviewer": override.get("reviewer"),
        "override_date": override.get("date"),
        "original_judge_verdict": verdict,
    }


def judge_prediction(task: dict, prediction: str,
                     judge_fn=None,
                     provider: str = "mock", model: str = "dry-run",
                     evaluated_model: str | None = None,
                     override: dict | None = None,
                     **provider_kwargs) -> dict:
    """Grade one prediction. ``judge_fn(prompt) -> text`` for tests/custom
    judges; otherwise the provider adapters are used (mock = dry-run)."""
    prompt = build_judge_prompt(task, prediction)
    record = None
    if judge_fn is not None:
        text = judge_fn(prompt)
        if isinstance(text, dict):  # a providers.generate record
            record, text = text, text.get("raw_output", "")
    elif providers.canonical_provider(provider) == "mock" \
            and not provider_kwargs.get("mock_responses"):
        # Dry-run verdict: uniform mid-scale, clearly labelled, so the
        # pipeline can be exercised without inventing a real judgment.
        text = json.dumps({"scores": {dim: 2 for dim in RUBRIC},
                           "critical_error": False,
                           "rationale": "dry-run placeholder verdict"})
        record = {"provider": "mock", "model_id": model, "dry_run": True}
    else:
        record = providers.generate(provider, model, prompt,
                                    **provider_kwargs)
        text = record["raw_output"]
    verdict = parse_verdict(text)
    verdict["id"] = task.get("id")
    verdict["judge_provider"] = (record or {}).get("provider", provider)
    verdict["judge_model"] = (record or {}).get("model_id", model)
    verdict["dry_run"] = bool((record or {}).get("dry_run"))
    if evaluated_model and verdict["judge_model"] == evaluated_model:
        # Methodology: judge must be a different family than the evaluated
        # model. Same exact id is the detectable case; flag, don't hide.
        verdict["same_model_warning"] = True
    if override is not None:
        verdict = apply_override(verdict, override)
        verdict["id"] = task.get("id")
    return verdict


def judge_tasks(tasks: list[dict], predictions: dict[str, str],
                overrides: dict[str, dict] | None = None,
                **kwargs) -> dict:
    """Grade all predicted tasks; returns verdicts plus a summary."""
    overrides = overrides or {}
    verdicts = [judge_prediction(task, predictions[task["id"]],
                                 override=overrides.get(task["id"]),
                                 **kwargs)
                for task in tasks if task["id"] in predictions]
    totals = [v["total"] for v in verdicts if v["total"] is not None]
    return {
        "verdicts": verdicts,
        "summary": {
            "n": len(verdicts),
            "scored": len(totals),
            "mean_total": round(sum(totals) / len(totals), 2)
            if totals else None,
            # An overridden verdict keeps its original parse_method for
            # audit, but it is no longer an unresolved parse failure.
            "parse_failures": sum(1 for v in verdicts
                                  if v["parse_method"] == "failed"
                                  and v["source"] == "llm_judge"),
            "overrides_applied": sum(1 for v in verdicts
                                     if v["source"] == "human_override"),
            "rubric_weights": dict(RUBRIC),
            "note": "LLM judge is pre-screen only; human judgment decides "
                    "headline scores (docs/methodology.md).",
        },
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="LLM-judge rubric grading (pre-screen only).")
    parser.add_argument("--data", default=str(REPO_ROOT / "data" / "dev.jsonl"))
    parser.add_argument("--predictions", required=True)
    parser.add_argument("--provider", default="mock",
                        choices=sorted(providers.PROVIDERS)
                        + sorted(providers.ALIASES))
    parser.add_argument("--model", default="dry-run")
    parser.add_argument("--overrides", help="human override JSON/JSONL file")
    parser.add_argument("--out", help="write verdicts JSON here")
    args = parser.parse_args(argv)
    try:
        tasks = [json.loads(line) for line in
                 Path(args.data).read_text(encoding="utf-8").splitlines()
                 if line.strip()]
        predictions = {}
        for line in Path(args.predictions).read_text(
                encoding="utf-8").splitlines():
            if line.strip():
                row = json.loads(line)
                predictions[row["id"]] = row["prediction"]
        overrides = load_overrides(args.overrides) if args.overrides else {}
        result = judge_tasks(tasks, predictions, overrides,
                             provider=args.provider, model=args.model)
    except (OSError, json.JSONDecodeError, KeyError, ValueError,
            providers.ProviderError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if args.out:
        Path(args.out).write_text(
            json.dumps(result, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8")
    print(json.dumps(result["summary"], ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
