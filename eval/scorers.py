"""Scoring functions for AmharicEval (standard library only).

Honest naming: ``char_ngram_f1`` is a character n-gram F1 overlap signal.
It is NOT chrF/chrF++ and must not be reported as such.

- exact_match: normalized equality, homophone-aware, acceptable answers
- containment_match: a gold/acceptable answer appearing verbatim (after
  normalization) as a contiguous, word-boundary span inside a longer
  answer, with anti-gaming guards (see its docstring)
- numeric_match: final-number parsing (Arabic digits, decimals, negatives,
  birr suffix, Amharic number words, Ethiopic numerals)
- char_ngram_f1: overlap signal with a length (copy) penalty
- extracted_char_ngram_f1: best answer segment (quoted/bold/line/sentence)
  scored with char_ngram_f1, then discounted for total verbosity, so a
  correct answer wrapped in explanation/markdown is not crushed while
  copy/shotgun dumping still decays toward 0
- instruction checks: strict programmatic format checks from task specs,
  plus declarative scoring directives (``strict_exact`` /
  ``allow_containment``) a task author can put in ``checks``

Fairness rule (scorer 1.1.0): verbosity alone is not wrongness. Content
credit comes from containment/extraction; format obedience is scored
separately by the declared checks, which still scale the score. Strict
categories (instruction, fidel-orthography, fidel-script,
register-transform) and strict checks (mcq, repetition, sorted_desc)
never get containment/extraction credit, because there the exact form
*is* the task.

Scorer 1.2.0 adds the differentiator categories (ethiopian-calendar,
geez-numerals, fidel-script, transliteration, register-transform,
proverb-completion, dialect-identification), a canonical-grammar
Ethiopic numeral parser (multiplier chains such as ፻፼ = 1,000,000;
malformed forms such as ፪፪ or ፩፻ earn no numeric credit), and a
``strict_fidel`` directive for tasks where a homophone fidel choice
(ጸ vs ፀ) is itself the answer.
"""
from __future__ import annotations

import math
import random
import re
import unicodedata
from collections import Counter
from functools import lru_cache

# Bump on any scoring-behaviour change; recorded in run manifests.
SCORER_VERSION = "1.2.0"

# Includes markdown scaffolding (* # ` > ~ _) and curly quotes so a bold/
# quoted answer normalizes to the answer itself. Ethiopic wordspace ፡ is
# handled separately in normalize() (it separates words, not joins them).
_PUNCT = "።፣፤፥፦፧፨.,!?;:\"'«»()[]{}-–—/\\|*#`>~_“”‘’"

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


def normalize(text: str, fold_homophones: bool = True) -> str:
    """NFC, lowercase, homophone-fold, strip punctuation, collapse space.

    ``fold_homophones=False`` keeps homophone fidel distinct (ጸ != ፀ);
    used only when a task declares the ``strict_fidel`` directive.
    """
    text = unicodedata.normalize("NFC", str(text)).strip().lower()
    text = text.replace("\u1361", " ")  # ፡ Ethiopic wordspace
    if fold_homophones:
        text = "".join(_HOMOPHONE_MAP.get(ch, ch) for ch in text)
    text = "".join(ch for ch in text if ch not in _PUNCT)
    return re.sub(r"\s+", " ", text).strip()


def exact_match(prediction: str, gold: str,
                acceptable: list[str] | None = None,
                fold_homophones: bool = True) -> float:
    pred = normalize(prediction, fold_homophones)
    candidates = [gold, *(acceptable or [])]
    return 1.0 if any(pred == normalize(c, fold_homophones)
                      for c in candidates) else 0.0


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
# Fraction words: "አንድ አራተኛ" is 0.25, never 1 (audit 2026-12-27, math-110).
_FRACTION_DENOMINATORS = {
    "ሦስተኛ": 3, "ሶስተኛ": 3, "አራተኛ": 4, "አምስተኛ": 5, "ስድስተኛ": 6,
    "ሰባተኛ": 7, "ስምንተኛ": 8, "ዘጠነኛ": 9, "አሥረኛ": 10, "አስረኛ": 10,
}
_FRACTION_WORDS = {"ግማሽ": 0.5, "ሩብ": 0.25}


def _ethiopic_marker(exponent: int) -> str:
    """Canonical marker for 100**exponent: ፻, ፼, ፻፼, ፼፼, ፻፼፼, ...

    ፻ is 100**1 and ፼ is 100**2, so ፻፼ is 100**3 = 1,000,000 (a
    hundred ten-thousands), never 100 + 10,000.
    """
    if exponent % 2:
        return "፻" + "፼" * ((exponent - 1) // 2)
    return "፼" * (exponent // 2)


def _parse_ethiopic(token: str) -> float | None:
    """Value of a canonical Ethiopic (Ge'ez) numeral, else None.

    Grammar: terms of strictly decreasing powers of 100. Each term is
    a coefficient 1-99 (tens symbol then ones symbol, either omitted
    if zero) times a marker for 100**k (k >= 1; the final units term
    has no marker). A coefficient of 1 is dropped before a marker --
    ፻ is 100, not ፩፻ -- except that a non-leading ፼-group keeps its
    ፩ (1,010,000 is ፻፼፩፼), because a bare marker there would merge
    into the previous term's marker chain. The classical ወ joiner
    between a tens and a ones symbol is accepted (፲ወ፩ = 11).

    Malformed forms (፪፪, ፪፲, ፲፲, ፻፻, ፩፻, ፩፼, ...) return None
    rather than a summed guess: they are not numbers in this system,
    so they earn no numeric credit. Verified by exhaustive canonical
    round-trip for 1..10000 plus structured large values in
    tests/test_differentiators_scorers.py.
    """
    if not token or len(token) > 32:
        # 32 symbols already cover numbers past 100**30; the cap also
        # bounds the segmentation search on dumped numeral strings.
        return None
    if "ወ" in token:
        joined = re.fullmatch(r"([፩-፼]*[፲-፺])ወ([፩-፱])([፻፼]*)", token)
        if joined is None:
            return None
        token = joined.group(1) + joined.group(2) + joined.group(3)
    if any(ch not in _ETHIOPIC_DIGITS for ch in token):
        return None

    @lru_cache(maxsize=None)
    def parse_terms(pos: int, max_exponent: int,
                    is_first: bool) -> frozenset:
        """All values the suffix token[pos:] can denote, with every
        term exponent < max_exponent."""
        # Coefficient options: (value or None if omitted, next pos).
        coefficients: list[tuple[int | None, int]] = [(None, pos)]
        first = _ETHIOPIC_DIGITS[token[pos]]
        if first < 10:  # ones symbol alone
            coefficients.append((first, pos + 1))
        elif first < 100:  # tens symbol, optionally followed by ones
            coefficients.append((first, pos + 1))
            if pos + 1 < len(token):
                second = _ETHIOPIC_DIGITS[token[pos + 1]]
                if second < 10:
                    coefficients.append((first + second, pos + 2))
        values: set[int] = set()
        for coefficient, after in coefficients:
            # Marker options: (exponent, end pos). Exponent 0 is the
            # markerless units term and must end the number.
            markers: list[tuple[int, int]] = []
            if coefficient is not None:
                markers.append((0, after))
            exponent = 1
            while exponent < max_exponent:
                marker = _ethiopic_marker(exponent)
                if after + len(marker) > len(token):
                    break  # marker lengths never shrink as exponent grows
                if token.startswith(marker, after):
                    markers.append((exponent, after + len(marker)))
                exponent += 1
            for exponent, end in markers:
                if coefficient is None:
                    # Dropped ፩: leading term, or a bare ፻ group.
                    if not (is_first or exponent == 1):
                        continue
                    value = 100 ** exponent
                elif coefficient == 1 and exponent >= 1:
                    # Explicit ፩ before a marker only where canonical
                    # form requires it: a non-leading ፼-group.
                    if is_first or exponent == 1:
                        continue
                    value = 100 ** exponent
                else:
                    value = coefficient * 100 ** exponent
                if end == len(token):
                    values.add(value)
                elif exponent > 0:
                    for rest in parse_terms(end, exponent, False):
                        values.add(value + rest)
        return frozenset(values)

    values = parse_terms(0, 2 * len(token) + 2, True)
    if len(values) != 1:
        return None  # malformed, or (defensively) ambiguous
    return float(next(iter(values)))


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
    for match in re.finditer(r"[፩-፼]+(?:ወ[፩-፼]+)?", cleaned):
        value = _parse_ethiopic(match.group())
        if value is not None:
            candidates.append((match.end(), value))
    # Homophone-fold so traditional spellings parse too: ሠላሳ == ሰላሳ (30),
    # never a stray ስድስት (6) — audit 2026-12-27, math-107.
    folded = "".join(_HOMOPHONE_MAP.get(ch, ch) for ch in cleaned)
    tokens = [(m.group(), m.start(), m.end())
              for m in re.finditer(r"[^\s።፣፤፥፦፧፨.,!?;:\"'«»()\[\]{}]+", folded)]
    for idx, (word, _start, end) in enumerate(tokens):
        if word in _FRACTION_WORDS:
            candidates.append((end, _FRACTION_WORDS[word]))
        if (word in _AMHARIC_ONES and idx + 1 < len(tokens)
                and tokens[idx + 1][0] in _FRACTION_DENOMINATORS):
            candidates.append((tokens[idx + 1][2],
                               _AMHARIC_ONES[word]
                               / _FRACTION_DENOMINATORS[tokens[idx + 1][0]]))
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


# Trailing unit words that do not change a calendar answer's value:
# "13 ወር", "365 ቀን", "2018 ዓም" are still purely numeric golds.
_CALENDAR_UNITS = {"ወር", "ወራት", "ቀን", "ቀናት", "ዓመት", "አመት", "ዓም",
                   "ሳምንት", "ሰዓት"}


def _pure_numeric_value(text: str) -> float | None:
    """Value if *text* is entirely one number, else None.

    Accepts Arabic digits (optional ordinal suffix: 13ኛው), Ethiopic
    numerals, Amharic number words, and a trailing calendar unit.
    A multi-part gold such as "መስከረም 1" or "1/1/2018" is NOT pure:
    reducing it to its final number would credit "ጥር 1" or a bare
    "2018" for a full date.
    """
    raw = str(text)
    # Separator-joined parts (dates, times, ranges) are multi-part;
    # normalize() would otherwise strip the separator and join the
    # digits ("1/1/2018" -> "112018").
    if "/" in raw or re.search(r"\d\s*[-:]\s*\d|\d\.\d+\.", raw):
        return None
    tokens = normalize(text).split()
    while len(tokens) > 1 and tokens[-1] in _CALENDAR_UNITS:
        tokens.pop()
    if not tokens:
        return None
    if len(tokens) == 1:
        token = re.sub(r"(ኛው|ኛ)$", "", tokens[0])
        if re.fullmatch(r"-?\d{1,3}(?:,\d{3})+(?:\.\d+)?|-?\d+(?:\.\d+)?",
                        token):
            return float(token.replace(",", ""))
        if re.fullmatch(r"[፩-፼]+(?:ወ[፩-፼]+)?", token):
            return _parse_ethiopic(token)
        if token in _FRACTION_WORDS:
            return _FRACTION_WORDS[token]
    if all(tok in _NUMBER_WORDS for tok in tokens) and \
            any(tok != "እና" for tok in tokens):
        return _parse_amharic_words(tokens)
    return None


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


# --- Fairness: containment / extraction credit for verbose answers ------
#
# Anti-gaming guards, all declarative and inspectable:
# 1. Contiguous word-boundary span only — scattered gold words earn 0.
# 2. Substantive candidate only: >= 2 normalized chars, never a bare
#    digit/letter (mcq/numeric have their own strict paths).
# 3. Negation veto: a negation token immediately around the span
#    ("አዲስ አበባ አይደለም") voids that occurrence.
# 4. Numeric-word candidates must be the prediction's *final* number,
#    so "አሥራ ሰባት" (17) never earns credit for gold "ሰባት" (7).
# 5. Verbosity decay: free up to max(3x candidate, candidate + 24
#    chars) — a normal sentence around even a 2-char answer — then
#    sqrt(free/pred_len) with no floor, so dumping the prompt / many
#    guesses decays toward 0.
# 6. Repetition discount: the same span 3+ times is discounted 2/n.
# 7. Enumeration cap: a candidate that is merely one item in a comma
#    list of >= 3 short guesses is capped at 1/n_items (shotgun);
#    numbered/bulleted alternatives cap at 1/sqrt(n); an explicit
#    line-initial ወይም ("or") alternative answer caps at 0.75, and
#    inline "X ወይም Y" hedging around a verbatim span caps at 0.5.
#    (Natural inline ወይም inside an explanation is not penalized.)
_NEGATION_TOKENS = {
    "አይደለም", "አይደለችም", "አይደሉም", "አይደለሁም", "አይደለንም", "አልሆነም",
    "አይሆንም", "not", "no", "never", "isnt", "isn", "dont", "cannot",
    "cant", "wont",
}
_ALTERNATIVE_TOKENS = {"ወይም", "ወይንም", "or"}


def verbosity_factor(pred_len: int, candidate_len: int,
                     allowance: float = 3.0, slack: int = 24) -> float:
    """1.0 within the free length, then sqrt decay (copy penalty)."""
    if candidate_len <= 0:
        return 0.0
    free = max(allowance * candidate_len, candidate_len + slack)
    if pred_len <= free:
        return 1.0
    return math.sqrt(free / pred_len)


def _subsequence_starts(tokens: list[str], span: list[str]) -> list[int]:
    if not span or len(span) > len(tokens):
        return []
    return [i for i in range(len(tokens) - len(span) + 1)
            if tokens[i:i + len(span)] == span]


def _occurrence_vetoed(tokens: list[str], start: int, span_len: int) -> bool:
    window = tokens[max(0, start - 2):start] + \
        tokens[start + span_len:start + span_len + 2]
    return any(tok in _NEGATION_TOKENS for tok in window)


def _enumeration_cap(prediction: str, candidate_norm: str,
                     verbatim: bool = True) -> float:
    if candidate_norm == normalize(prediction):
        return 1.0  # the answer itself, however it is worded
    cap = 1.0
    lines = [ln.strip() for ln in str(prediction).splitlines() if ln.strip()]
    listed = [ln for ln in lines
              if re.match(r"(?:\d+[.)]|[-*•])\s+", ln)]
    if len(listed) >= 2:
        cap = min(cap, 1.0 / math.sqrt(len(listed)))
    items = [normalize(part) for part in re.split(r"[,፣;፤]", str(prediction))]
    items = [item for item in items if item]
    if verbatim and len(items) >= 3 and candidate_norm in items and all(
            len(item.split()) <= max(3, len(candidate_norm.split()) + 1)
            for item in items):
        cap = min(cap, 1.0 / len(items))
    if any(normalize(line).split()[:1] and
           normalize(line).split()[0] in _ALTERNATIVE_TOKENS
           for line in lines):
        cap = min(cap, 0.75)
    return cap


def containment_match(prediction: str, gold: str,
                      acceptable: list[str] | None = None) -> float:
    """Credit in [0, 1] for a gold/acceptable answer contained verbatim
    (normalized, contiguous, word-boundary) in a longer prediction.

    A brief sentence around the answer earns ~1.0; the guards above
    keep negated, shotgun, repeated, and copy-dumped answers low.
    """
    pred_norm = normalize(prediction)
    pred_tokens = pred_norm.split()
    if not pred_tokens:
        return 0.0
    best = 0.0
    for candidate in [gold, *(acceptable or [])]:
        cand_norm = normalize(candidate)
        cand_tokens = cand_norm.split()
        if len(cand_norm) < 2 or not cand_tokens:
            continue  # bare letter/digit: strict paths own those
        if all(tok.replace(".", "").isdigit() for tok in cand_tokens):
            continue
        starts = _subsequence_starts(pred_tokens, cand_tokens)
        live = [s for s in starts
                if not _occurrence_vetoed(pred_tokens, s, len(cand_tokens))]
        if not live:
            continue
        if all(tok in _NUMBER_WORDS or tok in _FRACTION_WORDS
               or tok in _FRACTION_DENOMINATORS for tok in cand_tokens):
            # Numeric-word answer: it must be the final number stated,
            # not a fragment of a larger number or an earlier guess.
            if parse_final_number(prediction) != parse_final_number(candidate):
                continue
        credit = verbosity_factor(len(pred_norm), len(cand_norm))
        alternatives = sum(
            tok in _ALTERNATIVE_TOKENS
            for s in live
            for tok in pred_tokens[max(0, s - 3):s]
            + pred_tokens[s + len(cand_tokens):
                          s + len(cand_tokens) + 3])
        if alternatives:
            # Inline "X ወይም Y" hedging: 1/(k+1) for k alternatives.
            credit = min(credit, 1.0 / (alternatives + 1))
        if len(starts) >= 3:
            credit *= 2.0 / len(starts)
        credit = min(credit, _enumeration_cap(prediction, cand_norm))
        best = max(best, credit)
    return best


def extract_segments(prediction: str) -> list[str]:
    """Candidate answer segments: quoted/bold spans, lines, sentences,
    and the tail after a label colon/equals (``መልሱ፦ …``)."""
    text = str(prediction)
    segments: list[str] = []
    for pattern in (r"«([^»]+)»", r"“([^”]+)”", r'"([^"]+)"',
                    r"\*\*([^*]+)\*\*"):
        segments.extend(re.findall(pattern, text))
    for line in text.splitlines():
        line = re.sub(r"^\s*(?:\d+[.)]|[-*•#>]+)\s*", "", line).strip()
        if line:
            segments.append(line)
            for sep in ("፦", ":", "="):
                if sep in line:
                    tail = line.rsplit(sep, 1)[1].strip()
                    if tail:
                        segments.append(tail)
    segments.extend(part.strip() for part in
                    re.split(r"[።.!?;፤\n]+", text) if part.strip())
    seen: set[str] = set()
    unique = []
    for segment in segments:
        key = normalize(segment)
        if key and key not in seen:
            seen.add(key)
            unique.append(segment)
    return unique


def extracted_char_ngram_f1(prediction: str, gold: str,
                            acceptable: list[str] | None = None) -> float:
    """char_ngram_f1 of the best extracted answer segment, discounted
    for total verbosity / alternatives / repetition (guards above).

    Returns at least the whole-prediction char_ngram_f1, so extraction
    can only repair the verbose-answer penalty, never create a new one.
    """
    full = char_ngram_f1(prediction, gold, acceptable)
    pred_norm = normalize(prediction)
    pred_tokens = pred_norm.split()
    best = full
    for candidate in [gold, *(acceptable or [])]:
        cand_norm = normalize(candidate)
        if len(cand_norm) < 2:
            continue  # bare letter/digit: no extraction credit
        for segment in extract_segments(prediction):
            seg_norm = normalize(segment)
            if seg_norm == pred_norm:
                continue  # whole prediction: already in `full`
            score = char_ngram_f1(segment, candidate)
            if score <= 0:
                continue
            if seg_norm == cand_norm:
                starts = _subsequence_starts(pred_tokens, cand_norm.split())
                if starts and all(_occurrence_vetoed(
                        pred_tokens, s, len(cand_norm.split()))
                        for s in starts):
                    continue  # verbatim but negated: no credit
            credit = score * verbosity_factor(len(pred_norm), len(cand_norm))
            occurrences = pred_norm.count(seg_norm) if seg_norm else 0
            if occurrences >= 3:
                credit *= 2.0 / occurrences
            credit = min(credit, _enumeration_cap(
                prediction, cand_norm, verbatim=seg_norm == cand_norm))
            best = max(best, credit)
    return best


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


def check_contains_phrase(prediction: str, phrase: str) -> bool:
    """Declarative: phrase appears as a contiguous word-boundary span."""
    return bool(_subsequence_starts(normalize(prediction).split(),
                                    normalize(phrase).split()))


def check_not_contains_phrase(prediction: str, phrase: str) -> bool:
    return not check_contains_phrase(prediction, phrase)


# Scoring directives a task author may declare in ``checks``. They steer
# score_task (containment/extraction on or off) and are NOT pass/fail
# format checks, so run_checks excludes them from its results:
#   {"type": "strict_exact"}                    -> no containment credit
#   {"type": "allow_containment", "value": true/false}
#   {"type": "strict_fidel"}                    -> no containment credit
#       and homophone fidel stay distinct in exact match (ጸ != ፀ), for
#       tasks where the fidel choice itself is the answer. Without it,
#       homophone spellings fold, as elsewhere in AmharicEval.
DIRECTIVE_TYPES = {"strict_exact", "allow_containment", "strict_fidel"}

CHECK_TYPES = {
    "repetition", "sorted_desc", "amharic_script", "amharic_only", "mcq",
    "max_sentences", "forbidden_word", "required_word", "numeric",
    "contains", "not_contains",
} | DIRECTIVE_TYPES


def run_checks(prediction: str, checks: list[dict] | None) -> dict[str, bool]:
    results: dict[str, bool] = {}
    for spec in checks or []:
        kind = spec.get("type")
        if kind in DIRECTIVE_TYPES:
            continue  # scoring directive, not a format check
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
            elif kind == "contains":
                ok = check_contains_phrase(
                    prediction, spec.get("phrase", spec.get("word", "")))
            elif kind == "not_contains":
                ok = check_not_contains_phrase(
                    prediction, spec.get("phrase", spec.get("word", "")))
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
    # Differentiator categories (private set, ids diff-001..060).
    # ethiopian-calendar: exact/containment for month/date-name golds;
    # a purely numeric gold ("13", "365 ቀን", "፲፫") additionally takes
    # the numeric path in score_task, so 13 = አሥራ ሦስት = ፲፫.
    # geez-numerals: numeric value, so Arabic digits / Amharic number
    # words / canonical Ge'ez forms are equivalent (verbatim gold
    # always earns exact credit; malformed Ge'ez earns none).
    "ethiopian-calendar": "exact_match",
    "geez-numerals": "numeric_match",
    "fidel-script": "exact_match",
    "transliteration": "char_ngram_f1",
    "register-transform": "exact_match",
    "proverb-completion": "char_ngram_f1",
    "dialect-identification": "exact_match",
}


# Categories/checks where the exact form is the task itself: no
# containment/extraction credit unless the task author explicitly
# declares {"type": "allow_containment", "value": true} (mcq /
# repetition / sorted_desc stay strict even then).
_STRICT_CATEGORIES = {"instruction", "fidel-orthography", "fidel-script",
                      "register-transform"}
_STRICT_CHECKS = {"mcq", "repetition", "sorted_desc"}


def _containment_allowed(category: str, checks: list[dict] | None) -> bool:
    kinds = [c.get("type") for c in checks or []]
    if any(kind in _STRICT_CHECKS for kind in kinds):
        return False
    if any(kind in ("strict_exact", "strict_fidel") for kind in kinds):
        return False
    for spec in checks or []:
        if spec.get("type") == "allow_containment":
            return bool(spec.get("value", True))
    return category not in _STRICT_CATEGORIES


def score_task(category: str, prediction: str, gold: str,
               acceptable: list[str] | None = None,
               checks: list[dict] | None = None) -> dict:
    """Score one prediction; declared format checks scale the score by
    the fraction passed, and are reported separately as format failures.

    Content credit is fairness-adjusted (scorer 1.1.0): exact-match
    categories also accept guarded containment, char-F1 categories also
    accept the best extracted segment — see containment_match /
    extracted_char_ngram_f1. Raw exact/char-F1 values are still
    reported unchanged alongside, so old and new numbers stay auditable.
    """
    strict_fidel = any(c.get("type") == "strict_fidel"
                       for c in checks or [])
    em = exact_match(prediction, gold, acceptable,
                     fold_homophones=not strict_fidel)
    numeric = numeric_match(prediction, gold, acceptable)
    cf = char_ngram_f1(prediction, gold, acceptable)
    containment = containment_match(prediction, gold, acceptable)
    extracted = extracted_char_ngram_f1(prediction, gold, acceptable)
    applied = _containment_allowed(category, checks)
    primary_name = CATEGORY_SCORERS.get(category, "char_ngram_f1")
    if checks and any(c.get("type") == "mcq" for c in checks):
        primary_name = "exact_match"
    if primary_name == "exact_match":
        primary = max(em, containment) if applied else em
        if applied and containment > em:
            primary_name = "containment_match"
        if category == "ethiopian-calendar" and applied and \
                _pure_numeric_value(gold) is not None and numeric > primary:
            # Purely numeric calendar gold: 13 = አሥራ ሦስት = ፲፫, and a
            # verbose sentence ending in the right final number earns
            # credit. Month/date golds never reach this branch, so a
            # full date is never reduced to its final number.
            primary = numeric
            primary_name = "numeric_match"
    elif primary_name == "char_ngram_f1":
        primary = extracted if applied else cf
        if applied and extracted > cf:
            primary_name = "char_ngram_f1+extracted"
    else:
        primary = numeric
        if category == "geez-numerals" and em > primary:
            # Verbatim gold/acceptable always earns credit, even if an
            # author used a non-canonical form the parser rejects.
            primary = em
            primary_name = "exact_match"
    check_results = run_checks(prediction, checks)
    format_failure = bool(check_results) and not all(check_results.values())
    if check_results:
        passed = sum(check_results.values()) / len(check_results)
        primary = primary * passed
        if category == "instruction" and passed == 1.0 and em == 0.0:
            # Format obeyed, content differs from gold: 0.5 floor,
            # never a downgrade of earned containment credit.
            primary = max(primary, 0.5)
    return {
        "score": round(primary, 4),
        "scorer": primary_name,
        "exact_match": em,
        "containment_match": round(containment, 4),
        "containment_applied": applied,
        "numeric_match": numeric,
        "char_ngram_f1": round(cf, 4),
        "extracted_char_ngram_f1": round(extracted, 4),
        "checks": check_results,
        "format_failure": format_failure,
    }
