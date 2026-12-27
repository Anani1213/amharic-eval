#!/usr/bin/env python3
"""Score AmharicEval predictions (standard library only).

Usage:
    python3 eval/run_eval.py --dry-run
    python3 eval/run_eval.py --predictions preds.jsonl [--data data/dev.jsonl]
    python3 eval/run_eval.py --predictions preds.jsonl --json results.json
    python3 eval/run_eval.py --provider mock --model demo   # no network
    OPENROUTER_API_KEY=... python3 eval/run_eval.py \
        --provider openrouter --model <model-id> \
        --predictions-out preds.jsonl --json results.json

Predictions: JSONL, one {"id": ..., "prediction": "..."} per line.
Malformed input fails cleanly with line numbers (exit code 2).

Every run emits a reproducibility manifest (default ``manifest.json``;
``--manifest PATH`` to relocate, ``--no-manifest`` to skip): dataset and
predictions hashes, scorer/engine versions, hashes of the eval code
files (no git required), run config (never any API key), UTC + EAT
timestamps. The manifest is also embedded in the ``--json`` summary.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import sys
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from scorers import SCORER_VERSION, score_task, summarize  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parent.parent
EVAL_DIR = Path(__file__).resolve().parent
EVAL_ENGINE_VERSION = "2.0.0"
_CODE_FILES = ("run_eval.py", "scorers.py", "providers.py", "judge.py",
               "contamination.py")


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


def _sha256(path: Path) -> str | None:
    if not path.is_file():
        return None
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build_manifest(data_path: Path, predictions_path: Path | None,
                   n_tasks: int, config: dict,
                   started: datetime, finished: datetime) -> dict:
    """Reproducibility manifest. Config must never contain API keys."""
    eat = timezone(timedelta(hours=3))  # Africa/Addis_Ababa, no DST
    return {
        "manifest_version": 1,
        "eval_engine_version": EVAL_ENGINE_VERSION,
        "scorer_version": SCORER_VERSION,
        "started_utc": started.isoformat().replace("+00:00", "Z"),
        "finished_utc": finished.isoformat().replace("+00:00", "Z"),
        "finished_eat": finished.astimezone(eat).isoformat(),
        "dataset": {"path": str(data_path), "sha256": _sha256(data_path),
                    "bytes": data_path.stat().st_size
                    if data_path.is_file() else None,
                    "n_tasks": n_tasks},
        "predictions": ({"path": str(predictions_path),
                         "sha256": _sha256(predictions_path)}
                        if predictions_path else None),
        "code_files_sha256": {name: _sha256(EVAL_DIR / name)
                              for name in _CODE_FILES},
        "config": config,
        "python_version": platform.python_version(),
        "platform": platform.platform(),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Score AmharicEval predictions.")
    parser.add_argument("--data", default=str(REPO_ROOT / "data" / "dev.jsonl"))
    parser.add_argument("--predictions", help="JSONL file with id + prediction")
    parser.add_argument("--dry-run", action="store_true",
                        help="Score gold answers against themselves; no model calls.")
    parser.add_argument("--json", nargs="?", const="-", metavar="PATH",
                        help="Also emit a JSON summary (to PATH, or stdout with no PATH).")
    parser.add_argument("--manifest", nargs="?", const="manifest.json",
                        default="manifest.json", metavar="PATH",
                        help="Reproducibility manifest path (default manifest.json).")
    parser.add_argument("--no-manifest", action="store_true",
                        help="Do not write a manifest file.")
    parser.add_argument("--provider",
                        help="Generate predictions via this provider "
                             "(openrouter, huggingface, gemini, groq, mock).")
    parser.add_argument("--model", help="Exact model id for --provider.")
    parser.add_argument("--temperature", type=float, default=0.0,
                        help="Sampling temperature (default 0).")
    parser.add_argument("--predictions-out",
                        help="Save generated predictions (raw outputs and "
                             "per-call records) to this JSONL path.")
    parser.add_argument("--judge-provider",
                        help="Also grade with this judge provider "
                             "(mock = dry-run placeholder verdicts).")
    parser.add_argument("--judge-model", default="dry-run")
    parser.add_argument("--judge-overrides",
                        help="Human override JSON/JSONL; overrides win.")
    parser.add_argument("--check-contamination", action="store_true",
                        help="Flag prediction overlap vs the dev set "
                             "(and --heldout / canary if supplied).")
    parser.add_argument("--heldout",
                        help="Held-out JSONL for the contamination check "
                             "(content is never printed).")
    parser.add_argument("--canary-file",
                        help="File with the canary string for the "
                             "contamination check.")
    args = parser.parse_args()
    if sum(bool(x) for x in (args.dry_run, args.predictions,
                             args.provider)) != 1:
        parser.error("provide exactly one of --predictions, --dry-run, "
                     "or --provider")
    if args.provider and not args.model:
        parser.error("--provider requires --model")

    started = datetime.now(timezone.utc)
    provider_rows = None
    try:
        tasks = load_jsonl(Path(args.data), "data")
        for task in tasks:
            for field in ("id", "category", "prompt", "gold"):
                if field not in task:
                    raise InputError(f"task missing {field}: {task.get('id', task)!r}")
        if args.dry_run:
            predictions = {t["id"]: t["gold"] for t in tasks}
        elif args.provider:
            import providers
            provider_rows = providers.run_tasks(
                tasks, args.provider, args.model,
                temperature=args.temperature)
            predictions = {row["id"]: row["prediction"]
                           for row in provider_rows}
            if args.predictions_out:
                Path(args.predictions_out).write_text(
                    "".join(json.dumps(row, ensure_ascii=False) + "\n"
                            for row in provider_rows), encoding="utf-8")
        else:
            predictions = load_predictions(Path(args.predictions),
                                           {t["id"] for t in tasks})
    except InputError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except Exception as exc:  # provider errors: clean message, no key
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
    if provider_rows is not None:
        summary["provider_run"] = {
            "provider": provider_rows[0]["provider"] if provider_rows else None,
            "model_id": args.model,
            "temperature": args.temperature,
            "errors": sum(1 for row in provider_rows if "error" in row),
            "records": provider_rows,
        }
    try:
        if args.judge_provider:
            import judge
            overrides = judge.load_overrides(args.judge_overrides) \
                if args.judge_overrides else {}
            summary["judge"] = judge.judge_tasks(
                tasks, predictions, overrides,
                provider=args.judge_provider, model=args.judge_model,
                evaluated_model=args.model)
        if args.check_contamination:
            import contamination
            canary = None
            if args.canary_file:
                canary = Path(args.canary_file).read_text(
                    encoding="utf-8").strip() or None
            heldout = load_jsonl(Path(args.heldout), "heldout") \
                if args.heldout else None
            summary["contamination"] = contamination.check_contamination(
                [{"id": task_id, "prediction": text}
                 for task_id, text in predictions.items()],
                dev_tasks=tasks, heldout_tasks=heldout, canary=canary)
    except (InputError, OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except Exception as exc:  # judge provider errors: clean, no key
        print(f"error: {exc}", file=sys.stderr)
        return 2

    config = {
        "mode": "dry_run" if args.dry_run else
                "provider" if args.provider else "predictions",
        "provider": args.provider, "model": args.model,
        "temperature": args.temperature if args.provider else None,
        "judge_provider": args.judge_provider,
        "judge_model": args.judge_model if args.judge_provider else None,
        "judge_overrides": bool(args.judge_overrides),
        "contamination_check": bool(args.check_contamination),
        "heldout_supplied": bool(args.heldout),
        "canary_supplied": bool(args.canary_file),
    }
    manifest = build_manifest(
        Path(args.data),
        Path(args.predictions) if args.predictions else
        Path(args.predictions_out) if args.predictions_out else None,
        len(tasks), config, started, datetime.now(timezone.utc))
    summary["manifest"] = manifest
    manifest_path = None
    if not args.no_manifest:
        manifest_path = Path(args.manifest)
        manifest_path.write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8")

    if args.json == "-":
        print(json.dumps(summary, ensure_ascii=False, indent=2))
        if manifest_path:
            print(f"Manifest written to {manifest_path}", file=sys.stderr)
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
        if "judge" in summary:
            judge_summary = summary["judge"]["summary"]
            print(f"Judge pre-screen mean: {judge_summary['mean_total']} "
                  f"(n={judge_summary['n']}, "
                  f"overrides={judge_summary['overrides_applied']})")
        if "contamination" in summary:
            report = summary["contamination"]
            print(f"Contamination flags: {report['flagged_items']} of "
                  f"{report['checked']} checked {report['flags_by_type']}")
        if args.json:
            Path(args.json).write_text(
                json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8")
            print(f"JSON summary written to {args.json}")
        if manifest_path:
            print(f"Manifest written to {manifest_path}")
    return 1 if missing else 0


if __name__ == "__main__":
    raise SystemExit(main())
