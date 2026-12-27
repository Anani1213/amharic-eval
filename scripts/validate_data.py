#!/usr/bin/env python3
"""Validate AmharicEval dataset files (standard library only).

Checks: JSONL shape, field types, unique ids, duplicate prompts, NFC
normalization, known categories/difficulties/registers/check types,
acceptable_answers/checks/source/license structure, id prefixes.
"""
from __future__ import annotations

import json
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "eval"))
from scorers import CHECK_TYPES  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parent.parent
CATEGORIES = {
    "translation": "tr", "qa": "qa", "summarization": "sum",
    "proverbs": "prov", "reasoning": "rea", "instruction": "ins",
    "code-switching": "cs",
}
DIFFICULTIES = {"easy", "medium", "hard"}
REGISTERS = {"neutral", "formal-polite", "informal", "proverb",
             "transliterated", "code-switched"}
REQUIRED = {"id", "category", "difficulty", "register", "prompt", "gold",
            "acceptable_answers", "checks", "source", "license"}


def validate(path: Path) -> list[str]:
    errors: list[str] = []
    if not path.is_file():
        return [f"{path}: file not found"]
    seen_ids: set[str] = set()
    seen_prompts: dict[str, int] = {}
    counts: dict[str, int] = {}
    for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        where = f"{path.name}:{lineno}"
        try:
            row = json.loads(line)
        except json.JSONDecodeError as exc:
            errors.append(f"{where}: invalid JSON: {exc.msg}")
            continue
        if not isinstance(row, dict):
            errors.append(f"{where}: row is not a JSON object")
            continue
        missing = REQUIRED - row.keys()
        extra = row.keys() - REQUIRED
        if missing:
            errors.append(f"{where}: missing fields {sorted(missing)}")
            continue
        if extra:
            errors.append(f"{where}: unknown fields {sorted(extra)}")
        for field in ("id", "category", "difficulty", "register",
                      "prompt", "gold", "source", "license"):
            if not isinstance(row[field], str) or not row[field].strip():
                errors.append(f"{where}: {field} must be a non-empty string")
        if not isinstance(row["acceptable_answers"], list) or not all(
                isinstance(a, str) and a.strip() for a in row["acceptable_answers"]):
            errors.append(f"{where}: acceptable_answers must be a list of strings")
        if not isinstance(row["checks"], list):
            errors.append(f"{where}: checks must be a list")
        else:
            for spec in row["checks"]:
                if not isinstance(spec, dict) or spec.get("type") not in CHECK_TYPES:
                    errors.append(f"{where}: invalid check spec {spec!r}")
        for field in ("prompt", "gold"):
            if isinstance(row.get(field), str) and \
                    unicodedata.normalize("NFC", row[field]) != row[field]:
                errors.append(f"{where}: {field} is not NFC-normalized")
        if row["id"] in seen_ids:
            errors.append(f"{where}: duplicate id {row['id']}")
        seen_ids.add(row["id"])
        prompt_key = " ".join(str(row["prompt"]).split())
        if prompt_key in seen_prompts:
            errors.append(f"{where}: duplicate prompt (first at line "
                          f"{seen_prompts[prompt_key]})")
        seen_prompts[prompt_key] = lineno
        if row["category"] not in CATEGORIES:
            errors.append(f"{where}: unknown category {row['category']!r}")
        else:
            counts[row["category"]] = counts.get(row["category"], 0) + 1
            if not str(row["id"]).startswith(CATEGORIES[row["category"]] + "-"):
                errors.append(f"{where}: id {row['id']} prefix mismatch")
        if row["difficulty"] not in DIFFICULTIES:
            errors.append(f"{where}: unknown difficulty {row['difficulty']!r}")
        if row["register"] not in REGISTERS:
            errors.append(f"{where}: unknown register {row['register']!r}")
        if row["license"] != "CC-BY-4.0":
            errors.append(f"{where}: license must be CC-BY-4.0, got {row['license']!r}")
    print(f"{path.name}: {len(seen_ids)} tasks, "
          f"categories={dict(sorted(counts.items()))}")
    return errors


def main() -> int:
    paths = [Path(p) for p in sys.argv[1:]] or [REPO_ROOT / "data" / "dev.jsonl"]
    errors = [e for path in paths for e in validate(path)]
    if errors:
        print("\nVALIDATION FAILED:")
        for error in errors:
            print(" -", error)
        return 1
    print("Validation passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
