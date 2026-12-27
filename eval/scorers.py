"""Scoring functions for AmharicEval (standard library only).

Honest naming: ``char_ngram_f1`` is a character n-gram F1 overlap signal.
It is NOT chrF/chrF++ and must not be reported as such.

- exact_match: normalized equality, homophone-aware, acceptable answers
- numeric_match: final-number parsing (Arabic digits, decimals, negatives,
  birr suffix, Amharic number words, Ethiopic numerals)
- char_ngram_f1: overlap signal with a length (copy) penalty
- instruction checks: strict programmatic format checks from task specs
"""
from __future__ import annotations

import math
import random
import re
import unicodedata
from collections import Counter

# Bump on any scoring-behaviour change; recorded in run manifests.
SCORER_VERSION = "1.0.0"

_PUNCT = "።፣፤፥፦፧፨.,!?;:\"'«»()[]{}-–—/\\|"

# Homophone fidel series -> canonical series (same vowel order).
# ሀ/ሐ/ኀ, ሰ/ሠ, ጸ/ፀ, አ/ዐ are homophones in modern Amharic spelling.
_HOMOPHONE_SERIES = [
    ("\u1200", ["\u1210", "\u1280"]),  # ሀ <- ሐ, ኀ
    ("\u1230", ["\u1220"]),            # ሰ <- ሠ
    ("\u1338", ["\u1340"]),            # ጸ <- ፀ
    ("\u12a0", ["\u12d0"]),            # አ <- ዐ
]
_HOMOPHONE_MAP: dict[str, str] = {}
for _base, _alts in _HOMOPHONE_SERIES:
    for _alt in _alts:
        for _offset in range(8):
            _HOMOPHONE_MAP[chr(ord(_alt) + _offset)] = chr(ord(_base) + _offset)


def normalize(text: str) -> str:
    """NFC, lowercase, homophone-fold, strip punctuation, collapse space."""
    text = unicodedata.normalize("NFC", str(text)).strip().lower()
    text = "".join(_HOMOPHONE_MAP.get(ch, ch) for ch in text)
    text = "".join(ch for ch in text if ch not in _PUNCT)
    return re.sub(r"\s+", " ", text).strip()


def exact_match(prediction: str, gold: str, acceptable: list[str] | None = None) -> float:
    pred = normalize(prediction)
    candidates = [gold, *(acceptable or [])]
    return 1.0 if any(pred == normalize(c) for c in candidates) else 0.0


_ETHIOPIC_DIGITS = {
    "፩": 1, "፪": 2, "፫": 3, "፬": 4, "፭": 5, "፮": 6, "፯": 7, "፰": 8, "፱": 9,
    "፲": 10, "፳": 20, "፴": 30, "፵": 40, "፶": 50, "፷": 60, "፸": 70, "፹": 80,
    "፺": 90, "፻": 100, "፼": 10000,
}
_AMHARIC_ONES = {
    "ዜሮ": 0, "አንድ": 1, "ሁለት": 2, "ሦስት": 3, "ሶስት": 3, "አራት": 4,
    "አምስት": 5, "ስድስት": 6, "ሰባት": 7, "ስምንት": 8, "ዘጠኝ": 9,
}
_AMHARIC_TENS = {
    "አሥር": 10, "አስር": 10, "ሃያ": 20, "ሰላሳ": 30, "አርባ": 40, "ሃምሳ": 50,
    "አምሳ": 50, "ስድሳ": 60, "ሰባ": 70, "ሰማንያ": 80, "ዘጠና": 90,
}
_AMHARIC_SCALES = {"መቶ": 100, "ሺህ": 1000, "ሺ": 1000, "ሚሊዮን": 1000000}
_NEGATIVE_WORDS = {"አሉታዊ", "ሲቀነስ", "መቀነስ"}


def _parse_ethiopic(token: str) -> float | None:
    if not token or any(ch not in _ETHIOPIC_DIGITS for ch in token):
        return None
    total, current = 0, 0
    for ch in token:
        value = _ETHIOPIC_DIGITS[ch]
        if value >= 100:
            current = (current or 1) * value
            total += current
            current = 0
        else:
            current += value
    return float(total + current)


def _parse_amharic_words(words: list[str]) -> float | None:
    if not words:
        return None
    if "ነጥብ" in words:
        idx = words.index("ነጥብ")
        whole = _parse_amharic_words(words[:idx])
        frac_words = words[idx + 1:]
        if whole is None or not frac_words:
            return None
        if all(w in _AMHARIC_ONES for w in frac_words):
            frac = "".join(str(_AMHARIC_ONES[w]) for w in frac_words)
        else:
            frac_val = _parse_amharic_words(frac_words)
            if frac_val is None:
                return None
            frac = str(int(frac_val))
        sign = -1 if whole < 0 else 1
        return whole + sign * float("0." + frac)
    total, current, seen = 0.0, 0.0, False
    i = 0
    while i < len(words):
        word = words[i]
        if word in ("አሥራ", "አስራ"):
            if i + 1 < len(words) and words[i + 1] in _AMHARIC_ONES:
                current += 10 + _AMHARIC_ONES[words[i + 1]]
                i += 2
                seen = True
                continue
            current += 10
        elif word in _AMHARIC_ONES:
            current += _AMHARIC_ONES[word]
        elif word in _AMHARIC_TENS:
            current += _AMHARIC_TENS[word]
        elif word in _AMHARIC_SCALES:
            scale = _AMHARIC_SCALES[word]
            if scale == 100:
                current = (current or 1) * 100
            else:
                total += (current or 1) * scale
                current = 0
        elif word == "እና":
            pass
        else:
            return None
        seen = True
        i += 1
    return (total + current) if seen else None


_NUMBER_WORDS = (
    set(_AMHARIC_ONES) | set(_AMHARIC_TENS) | set(_AMHARIC_SCALES)
    | {"አሥራ", "አስራ", "ነጥብ", "እና"}
)


def parse_final_number(text: str) -> float | None:
    """Final number in *text*, or None. "2.5" is 2.5 (never 25);
    "-5" is -5 (never 5). Handles birr suffix, Amharic number words,
    and Ethiopic numerals."""
    if text is None:
        return None
    cleaned = unicodedata.normalize("NFC", str(text)).strip()
    cleaned = re.sub(r"ብር\s*$", "", cleaned).strip()
    candidates: list[tuple[int, float]] = []
    for match in re.finditer(r"-?\d{1,3}(?:,\d{3})+(?:\.\d+)?|-?\d+(?:\.\d+)?", cleaned):
        candidates.append((match.end(), float(match.group().replace(",", ""))))
    for match in re.finditer(r"[፩-፼]+", cleaned):
        value = _parse_ethiopic(match.group())
        if value is not None:
            candidates.append((match.end(), value))
    tokens = [(m.group(), m.start(), m.end())
              for m in re.finditer(r"[^\s።፣፤፥፦፧፨.,!?;:\"'«»()\[\]{}]+", cleaned)]
    i = 0
    while i < len(tokens):
        word = tokens[i][0]
        negative = word in _NEGATIVE_WORDS
        start = i + 1 if negative else i
        if start < len(tokens) and tokens[start][0] in _NUMBER_WORDS:
            j, phrase = start, []
            while j < len(tokens) and tokens[j][0] in _NUMBER_WORDS:
                phrase.append(tokens[j][0])
                j += 1
            value = _parse_amharic_words(phrase)
            if value is not None:
                candidates.append((tokens[j - 1][2], -value if negative else value))
            i = j
        else:
            i += 1
    if not candidates:
        return None
    candidates.sort(key=lambda item: item[0])
    return candidates[-1][1]


def numeric_match(prediction: str, gold: str,
                  acceptable: list[str] | None = None,
                  tolerance: float = 1e-6) -> float:
    pred_value = parse_final_number(prediction)
    if pred_value is None:
        return 0.0
    for candidate in [gold, *(acceptable or [])]:
        gold_value = parse_final_number(candidate)
        if gold_value is None:
            continue
        if abs(pred_value - gold_value) <= max(tolerance, abs(gold_value) * 1e-9):
            return 1.0
    return 0.0


def _char_ngrams(text: str, n: int) -> Counter:
    text = re.sub(r"\s+", " ", normalize(text))
    if len(text) < n:
        return Counter([text]) if text else Counter()
    return Counter(text[i:i + n] for i in range(len(text) - n + 1))


def char_ngram_f1(prediction: str, gold: str,
                  acceptable: list[str] | None = None, max_n: int = 4) -> float:
    """Mean character n-gram F1 (n=1..4) with a length/copy penalty.

    When the prediction is much longer than the gold (e.g. it copies the
    prompt), the score is multiplied by sqrt(len(gold)/len(prediction)).
    Overlap signal only — not chrF/chrF++.
    """
    best = 0.0
    for candidate in [gold, *(acceptable or [])]:
        pred_norm, gold_norm = normalize(prediction), normalize(candidate)
        if not pred_norm and not gold_norm:
            return 1.0
        if not pred_norm or not gold_norm:
            continue
        scores = []
        for n in range(1, max_n + 1):
            pred_grams = _char_ngrams(prediction, n)
            gold_grams = _char_ngrams(candidate, n)
            overlap = sum((pred_grams & gold_grams).values())
            if overlap == 0:
                scores.append(0.0)
                continue
            precision = overlap / sum(pred_grams.values())
            recall = overlap / sum(gold_grams.values())
            scores.append(2 * precision * recall / (precision + recall))
        score = sum(scores) / len(scores)
        if len(pred_norm) > 1.5 * len(gold_norm):
            score *= math.sqrt(len(gold_norm) / len(pred_norm))
        best = max(best, score)
    return best


char_f1 = char_ngram_f1  # backwards-compatible alias


def check_repetition(prediction: str, word: str, count: int) -> bool:
    """True only if the whole answer is `word` repeated `count` times."""
    parts = [p.strip() for p in re.split(r"[,፣]", prediction) if p.strip()]
    if len(parts) == 1 and count > 1:
        parts = prediction.split()
    return len(parts) == count and all(normalize(p) == normalize(word) for p in parts)


def check_sorted_desc(prediction: str, numbers: list[float] | None = None) -> bool:
    """True if answer is exactly the expected numbers descending, nothing else."""
    found = [float(x) for x in re.findall(r"-?\d+(?:\.\d+)?", prediction)]
    residue = re.sub(r"[\s,፣።]", "", re.sub(r"-?\d+(?:\.\d+)?", "", prediction))
    if residue:
        return False
    if numbers is not None:
        return found == sorted([float(n) for n in numbers], reverse=True)
    return len(found) >= 2 and found == sorted(found, reverse=True) \
        and len(set(found)) == len(found)


def check_amharic_script(prediction: str) -> bool:
    return any("\u1200" <= ch <= "\u137f" for ch in prediction)


def check_amharic_only(prediction: str) -> bool:
    return check_amharic_script(prediction) and not re.search(r"[A-Za-z]", prediction)


def check_mcq(prediction: str, options: list[str] | None = None) -> bool:
    text = prediction.strip().upper().rstrip(".።)")
    allowed = [o.upper() for o in (options or ["A", "B", "C", "D"])]
    return text in allowed


def check_max_sentences(prediction: str, count: int = 1) -> bool:
    sentences = [s for s in re.split(r"[።.!?]+", prediction.strip()) if s.strip()]
    return 0 < len(sentences) <= count


def check_forbidden_word(prediction: str, word: str) -> bool:
    return normalize(word) not in normalize(prediction).split()


def check_required_word(prediction: str, word: str) -> bool:
    return normalize(word) in normalize(prediction)


CHECK_TYPES = {
    "repetition", "sorted_desc", "amharic_script", "amharic_only", "mcq",
    "max_sentences", "forbidden_word", "required_word", "numeric",
}


def run_checks(prediction: str, checks: list[dict] | None) -> dict[str, bool]:
    results: dict[str, bool] = {}
    for spec in checks or []:
        kind = spec.get("type")
        try:
            if kind == "repetition":
                ok = check_repetition(prediction, spec["word"], int(spec["count"]))
            elif kind == "sorted_desc":
                ok = check_sorted_desc(prediction, spec.get("numbers"))
            elif kind == "amharic_script":
                ok = check_amharic_script(prediction)
            elif kind == "amharic_only":
                ok = check_amharic_only(prediction)
            elif kind == "mcq":
                ok = check_mcq(prediction, spec.get("options"))
            elif kind == "max_sentences":
                ok = check_max_sentences(prediction, int(spec.get("count", 1)))
            elif kind == "forbidden_word":
                ok = check_forbidden_word(prediction, spec["word"])
            elif kind == "required_word":
                ok = check_required_word(prediction, spec["word"])
            elif kind == "numeric":
                ok = parse_final_number(prediction) is not None
            else:
                ok = False
        except (KeyError, TypeError, ValueError):
            ok = False
        results[str(kind)] = bool(ok)
    return results


def wilson_interval(successes: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (0.0, 0.0)
    p = successes / n
    denom = 1 + z * z / n
    center = (p + z * z / (2 * n)) / denom
    margin = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return (max(0.0, center - margin), min(1.0, center + margin))


def bootstrap_interval(scores: list[float], iterations: int = 2000,
                       seed: int = 20261227) -> tuple[float, float]:
    if not scores:
        return (0.0, 0.0)
    if len(set(scores)) == 1:
        return (scores[0], scores[0])
    rng = random.Random(seed)
    n = len(scores)
    means = sorted(sum(scores[rng.randrange(n)] for _ in range(n)) / n
                   for _ in range(iterations))
    return (means[int(0.025 * iterations)],
            means[min(iterations - 1, int(0.975 * iterations))])


def summarize(scores: list[float]) -> dict:
    """Mean, n, 95% CI (Wilson if all binary, else bootstrap)."""
    n = len(scores)
    if n == 0:
        return {"mean": None, "n": 0, "ci95": [None, None], "ci_method": None}
    mean = sum(scores) / n
    if all(s in (0.0, 1.0) for s in scores):
        low, high = wilson_interval(int(sum(scores)), n)
        method = "wilson"
    else:
        low, high = bootstrap_interval(scores)
        method = "bootstrap"
    return {"mean": round(mean, 4), "n": n,
            "ci95": [round(low, 4), round(high, 4)], "ci_method": method}


CATEGORY_SCORERS = {
    "translation": "char_ngram_f1",
    "qa": "exact_match",
    "summarization": "char_ngram_f1",
    "proverbs": "char_ngram_f1",
    "reasoning": "numeric_match",
    "instruction": "exact_match",
    "code-switching": "char_ngram_f1",
    # Held-out expansion categories (v0.2, private set)
    "dialect-register": "char_ngram_f1",
    "fidel-orthography": "exact_match",
    "math-word": "numeric_match",
    "cultural-reasoning": "char_ngram_f1",
    "safety-refusal": "char_ngram_f1",
    "long-context": "exact_match",
    "transliteration-robustness": "char_ngram_f1",
}


def score_task(category: str, prediction: str, gold: str,
               acceptable: list[str] | None = None,
               checks: list[dict] | None = None) -> dict:
    """Score one prediction; declared format checks scale the score by
    the fraction passed, and are reported separately as format failures."""
    em = exact_match(prediction, gold, acceptable)
    numeric = numeric_match(prediction, gold, acceptable)
    cf = char_ngram_f1(prediction, gold, acceptable)
    primary_name = CATEGORY_SCORERS.get(category, "char_ngram_f1")
    primary = {"exact_match": em, "numeric_match": numeric,
               "char_ngram_f1": cf}[primary_name]
    if checks and any(c.get("type") == "mcq" for c in checks):
        primary_name, primary = "exact_match", em
    check_results = run_checks(prediction, checks)
    format_failure = bool(check_results) and not all(check_results.values())
    if check_results:
        passed = sum(check_results.values()) / len(check_results)
        primary = primary * passed
        if category == "instruction" and passed == 1.0 and em == 0.0:
            primary = 0.5  # format obeyed, content differs from gold
    return {
        "score": round(primary, 4),
        "scorer": primary_name,
        "exact_match": em,
        "numeric_match": numeric,
        "char_ngram_f1": round(cf, 4),
        "checks": check_results,
        "format_failure": format_failure,
    }
