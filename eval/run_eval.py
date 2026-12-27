#!/usr/bin/env python3
"""Score AmharicEval predictions (standard library only).

Usage:
    python3 eval/run_eval.py --dry-run
    python3 eval/run_eval.py --predictions preds.jsonl [--data data/dev.jsonl]
    python3 eval/run_eval.py --predictions preds.jsonl --json results.json

Predictions: JSONL, one {"id": ..., "prediction": "..."} per line.
Malformed input fails cleanly with line numbers (exit code 2).
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from scorers import score_task, summarize  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parent.parent


class InputError(Exception):
    pass


def load_jsonl(path: Path, kind: str) -> list[dict]:
    if not path.is_file():
        raise InputError(f"{kind} file not found: {path}")
    rows = []
    for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError as exc:
            raise InputError(f"{path}:{lineno}: invalid JSON: {exc.msg}") from exc
        if not isinstance(row, dict):
            raise InputError(f"{path}:{lineno}: expected a JSON object")
        rows.append(row)
    if not rows:
        raise InputError(f"{path}: no rows found")
    return rows


def load_predictions(path: Path, task_ids: set[str]) -> dict[str, str]:
    predictions: dict[str, str] = {}
    for row in load_jsonl(path, "predictions"):
        if "id" not in row or "prediction" not in row:
            raise InputError(f"prediction row missing id/prediction: {row!r}")
        if not isinstance(row["id"], str) or not isinstance(row["prediction"], str):
            raise InputError(f"id and prediction must be strings: {row!r}")
        if row["id"] in predictions:
            raise InputError(f"duplicate prediction id: {row['id']}")
        if row["id"] not in task_ids:
            raise InputError(f"unknown task id in predictions: {row['id']}")
        predictions[row["id"]] = row["prediction"]
    return predictions


def main() -> int:
    parser = argparse.ArgumentParser(description="Score AmharicEval predictions.")
    parser.add_argument("--data", default=str(REPO_ROOT / "data" / "dev.jsonl"))
    parser.add_argument("--predictions", help="JSONL file with id + prediction")
    parser.add_argument("--dry-run", action="store_true",
                        help="Score gold answers against themselves; no model calls.")
    parser.add_argument("--json", nargs="?", const="-", metavar="PATH",
                        help="Also emit a JSON summary (to PATH, or stdout with no PATH).")
    args = parser.parse_args()
    if not args.dry_run and not args.predictions:
        parser.error("provide --predictions or --dry-run")
    try:
        tasks = load_jsonl(Path(args.data), "data")
        for task in tasks:
            for field in ("id", "category", "prompt", "gold"):
                if field not in task:
                    raise InputError(f"task missing {field}: {task.get('id', task)!r}")
        if args.dry_run:
            predictions = {t["id"]: t["gold"] for t in tasks}
        else:
            predictions = load_predictions(Path(args.predictions),
                                           {t["id"] for t in tasks})
    except InputError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    per_category: dict[str, list[float]] = defaultdict(list)
    per_task, missing, format_failures = [], [], 0
    for task in tasks:
        pred = predictions.get(task["id"])
        if pred is None:
            missing.append(task["id"])
            continue
        result = score_task(task["category"], pred, task["gold"],
                            task.get("acceptable_answers"), task.get("checks"))
        per_category[task["category"]].append(result["score"])
        format_failures += int(result["format_failure"])
        per_task.append({"id": task["id"], "category": task["category"], **result})

    summary = {
        "dry_run": bool(args.dry_run),
        "overall": summarize([s for v in per_category.values() for s in v]),
        "categories": {c: summarize(per_category[c]) for c in sorted(per_category)},
        "format_failures": format_failures,
        "missing": missing,
        "tasks": per_task,
    }
    if args.json == "-":
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    else:
        if args.dry_run:
            print("DRY RUN: scoring gold answers against themselves (expect 1.000).")
        for row in per_task:
            flag = " FORMAT-FAIL" if row["format_failure"] else ""
            print(f"{row['id']}\t{row['category']}\t{row['scorer']}\t{row['score']:.3f}{flag}")
        print("\nCategory means (95% CI, n):")
        for category, stats in summary["categories"].items():
            low, high = stats["ci95"]
            print(f"  {category}: {stats['mean']:.3f} [{low:.3f}, {high:.3f}] "
                  f"({stats['ci_method']}, n={stats['n']})")
        overall = summary["overall"]
        if overall["n"]:
            low, high = overall["ci95"]
            print(f"Overall: {overall['mean']:.3f} [{low:.3f}, {high:.3f}] "
                  f"({overall['ci_method']}, n={overall['n']})")
        print(f"Format failures: {format_failures}")
        if missing:
            print(f"Missing predictions for: {', '.join(missing)}")
        if args.json:
            Path(args.json).write_text(
                json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8")
            print(f"JSON summary written to {args.json}")
    return 1 if missing else 0


if __name__ == "__main__":
    raise SystemExit(main())
