"""Contamination checks for AmharicEval (stdlib only).

Word n-gram overlap between candidate texts (model outputs or prompts
someone proposes to add) and reference texts: the public dev set, an
optional held-out set, and an optional canary string. Flags exact
duplicates, near duplicates, and substantial n-gram overlap.

Privacy rule: reports contain counts, ratios and reference ids only —
never reference text or shared n-gram strings — so running this against
held-out material cannot leak it into a report. The canary value itself
is likewise never printed; pass it via a file or the
``AMHARICEVAL_CANARY`` environment variable, not on the command line.

Honest scope: this detects surface overlap. It cannot prove a model
never saw a paraphrase, and a correct short answer matching its own
gold is expected, not contamination — same-task dev references are
therefore excluded by default (``exclude_same_id=True``).
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from scorers import normalize  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parent.parent

DEFAULT_NGRAM = 5
NEAR_DUPLICATE_JACCARD = 0.8
NEAR_DUPLICATE_CONTAINMENT = 0.9
OVERLAP_CONTAINMENT = 0.5
# Canary strings embedded in a held-out release should start with this
# prefix, e.g. "AMHARICEVAL-CANARY-<random>". No canary is embedded in
# any current release; this checker only recognises the format/value
# it is given.
CANARY_PREFIX = "AMHARICEVAL-CANARY-"
_CANARY_RE = re.compile(re.escape(CANARY_PREFIX) + r"[A-Za-z0-9_-]+")


def words(text: str) -> list[str]:
    return normalize(text).split()


def word_ngrams(text: str, n: int = DEFAULT_NGRAM) -> set[tuple]:
    tokens = words(text)
    if not tokens:
        return set()
    if len(tokens) < n:  # short text: the whole sequence is its one gram
        return {tuple(tokens)}
    return {tuple(tokens[i:i + n]) for i in range(len(tokens) - n + 1)}


def _longest_common_ngram(a: list[str], b: list[str]) -> int:
    """Length (in words) of the longest shared contiguous word sequence."""
    if not a or not b:
        return 0
    b_grams_by_len: dict[int, set[tuple]] = {}

    def grams(tokens, length):
        return {tuple(tokens[i:i + length])
                for i in range(len(tokens) - length + 1)}

    low, high = 0, min(len(a), len(b))
    while low < high:  # binary search the longest shared length
        mid = (low + high + 1) // 2
        if mid not in b_grams_by_len:
            b_grams_by_len[mid] = grams(b, mid)
        if grams(a, mid) & b_grams_by_len[mid]:
            low = mid
        else:
            high = mid - 1
    return low


def compare(candidate: str, reference: str,
            ngram: int = DEFAULT_NGRAM) -> dict:
    """Overlap metrics between two texts (no text in the result)."""
    cand_words, ref_words = words(candidate), words(reference)
    cand_grams = word_ngrams(candidate, ngram)
    ref_grams = word_ngrams(reference, ngram)
    shared = cand_grams & ref_grams
    union = cand_grams | ref_grams
    return {
        "exact": bool(cand_words) and cand_words == ref_words,
        "jaccard": round(len(shared) / len(union), 4) if union else 0.0,
        # Fraction of the reference's n-grams present in the candidate.
        "containment": round(len(shared) / len(ref_grams), 4)
        if ref_grams else 0.0,
        "shared_ngrams": len(shared),
        "reference_ngrams": len(ref_grams),
        "longest_common_ngram_words": _longest_common_ngram(cand_words,
                                                            ref_words),
    }


def _classify(metrics: dict, ngram: int) -> str | None:
    if metrics["exact"]:
        return "exact_duplicate"
    if metrics["jaccard"] >= NEAR_DUPLICATE_JACCARD or \
            metrics["containment"] >= NEAR_DUPLICATE_CONTAINMENT:
        return "near_duplicate"
    if metrics["containment"] >= OVERLAP_CONTAINMENT or \
            metrics["longest_common_ngram_words"] >= ngram:
        return "ngram_overlap"
    return None


def check_canary(text: str, canary: str | None = None) -> bool:
    """True if *text* contains the canary value or a canary-format string."""
    if canary and canary in text:
        return True
    return bool(_CANARY_RE.search(text or ""))


def check_text(text: str, references: list[dict],
               ngram: int = DEFAULT_NGRAM,
               canary: str | None = None) -> list[dict]:
    """Flags for one candidate against [{id, kind, text}] references."""
    flags = []
    if check_canary(text, canary):
        flags.append({"reference_id": "canary", "kind": "canary",
                      "match_type": "canary_present"})
    for ref in references:
        metrics = compare(text, ref["text"], ngram)
        match_type = _classify(metrics, ngram)
        if match_type:
            flags.append({"reference_id": ref["id"], "kind": ref["kind"],
                          "match_type": match_type, **metrics})
    return flags


def build_references(dev_tasks: list[dict] | None = None,
                     heldout_tasks: list[dict] | None = None) -> list[dict]:
    """Reference texts from dev/held-out tasks (prompt + gold each).

    Held-out references get opaque ids (``heldout-1`` ...) so a report
    never reveals held-out task ids or content.
    """
    references = []
    for task in dev_tasks or []:
        for field, kind in (("prompt", "dev_prompt"), ("gold", "dev_gold")):
            if task.get(field):
                references.append({"id": task["id"], "kind": kind,
                                   "text": task[field]})
    for index, task in enumerate(heldout_tasks or [], 1):
        for field in ("prompt", "gold"):
            if task.get(field):
                references.append({"id": f"heldout-{index}",
                                   "kind": f"heldout_{field}",
                                   "text": task[field]})
    return references


def check_contamination(items: list[dict],
                        dev_tasks: list[dict] | None = None,
                        heldout_tasks: list[dict] | None = None,
                        canary: str | None = None,
                        ngram: int = DEFAULT_NGRAM,
                        exclude_same_id: bool = True) -> dict:
    """Check [{id, text|prediction|prompt}] items; returns flags + summary.

    With ``exclude_same_id``, a candidate is not compared with its own
    task's dev prompt/gold (a correct answer matching its gold is the
    point of the benchmark). Held-out and canary checks always apply.
    """
    references = build_references(dev_tasks, heldout_tasks)
    results = []
    for item in items:
        text = item.get("text") or item.get("prediction") \
            or item.get("prompt") or ""
        refs = [r for r in references
                if not (exclude_same_id and r["kind"].startswith("dev_")
                        and r["id"] == item.get("id"))]
        flags = check_text(text, refs, ngram=ngram, canary=canary)
        if flags:
            results.append({"id": item.get("id"), "flags": flags})
    by_type: dict[str, int] = {}
    for result in results:
        for flag in result["flags"]:
            by_type[flag["match_type"]] = by_type.get(flag["match_type"], 0) + 1
    return {
        "checked": len(items),
        "flagged_items": len(results),
        "flags_by_type": by_type,
        "ngram": ngram,
        "references": {"dev": sum(1 for r in references
                                  if r["kind"].startswith("dev_")),
                       "heldout": sum(1 for r in references
                                      if r["kind"].startswith("heldout_")),
                       "canary_supplied": bool(canary)},
        "results": results,
        "note": "Surface n-gram overlap only; absence of flags does not "
                "prove a model never saw paraphrased material.",
    }


def _load_jsonl(path) -> list[dict]:
    return [json.loads(line) for line in
            Path(path).read_text(encoding="utf-8").splitlines()
            if line.strip()]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Check predictions/prompts for dataset contamination.")
    parser.add_argument("--predictions", required=True,
                        help="JSONL with id + prediction (or prompt/text)")
    parser.add_argument("--data", default=str(REPO_ROOT / "data" / "dev.jsonl"),
                        help="dev set JSONL (reference)")
    parser.add_argument("--heldout",
                        help="held-out JSONL (reference; never printed)")
    parser.add_argument("--canary-file",
                        help="file containing the canary string "
                             "(or set AMHARICEVAL_CANARY)")
    parser.add_argument("--ngram", type=int, default=DEFAULT_NGRAM)
    parser.add_argument("--include-same-id", action="store_true",
                        help="also compare against the item's own dev task")
    parser.add_argument("--out", help="write the report JSON here")
    parser.add_argument("--fail-on-flag", action="store_true",
                        help="exit 1 if anything is flagged")
    args = parser.parse_args(argv)
    try:
        canary = None
        if args.canary_file:
            canary = Path(args.canary_file).read_text(
                encoding="utf-8").strip() or None
        elif os.environ.get("AMHARICEVAL_CANARY"):
            canary = os.environ["AMHARICEVAL_CANARY"]
        report = check_contamination(
            _load_jsonl(args.predictions),
            dev_tasks=_load_jsonl(args.data),
            heldout_tasks=_load_jsonl(args.heldout) if args.heldout else None,
            canary=canary, ngram=args.ngram,
            exclude_same_id=not args.include_same_id)
    except (OSError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if args.out:
        Path(args.out).write_text(
            json.dumps(report, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8")
    print(f"checked={report['checked']} flagged={report['flagged_items']} "
          f"by_type={report['flags_by_type']}")
    return 1 if args.fail_on_flag and report["flagged_items"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
