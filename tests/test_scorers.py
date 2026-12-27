import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "eval"))
from scorers import (  # noqa: E402
    bootstrap_interval, char_ngram_f1, check_amharic_only, check_mcq,
    check_repetition, check_sorted_desc, exact_match, normalize,
    numeric_match, parse_final_number, run_checks, score_task, summarize,
    wilson_interval,
)


class TestNormalize(unittest.TestCase):
    def test_punctuation_and_case(self):
        self.assertEqual(normalize("  Hello,  World። "), "hello world")

    def test_homophones_fold(self):
        # ሐ/ኀ -> ሀ, ሠ -> ሰ, ፀ -> ጸ, ዐ -> አ
        self.assertEqual(normalize("ሐገር"), normalize("ሀገር"))
        self.assertEqual(normalize("ኀገር"), normalize("ሀገር"))
        self.assertEqual(normalize("ሠላም"), normalize("ሰላም"))
        self.assertEqual(normalize("ፀሎት"), normalize("ጸሎት"))
        self.assertEqual(normalize("ዐለም"), normalize("አለም"))

    def test_acceptable_answers(self):
        self.assertEqual(exact_match("አዲስ አበባ ናት", "አዲስ አበባ",
                                     ["አዲስ አበባ ናት"]), 1.0)


class TestNumeric(unittest.TestCase):
    def test_decimal_is_not_integer(self):  # P0 regression: 2.5 != 25
        self.assertEqual(parse_final_number("2.5"), 2.5)
        self.assertEqual(numeric_match("25", "2.5"), 0.0)
        self.assertEqual(numeric_match("2.50", "2.5"), 1.0)

    def test_negative_is_not_positive(self):  # P0 regression
        self.assertEqual(parse_final_number("-5"), -5.0)
        self.assertEqual(numeric_match("5", "-5"), 0.0)
        self.assertEqual(numeric_match("አሉታዊ አምስት", "-5"), 1.0)

    def test_birr_suffix_and_final_number(self):
        self.assertEqual(parse_final_number("60 ብር"), 60.0)
        self.assertEqual(parse_final_number("መልሱ 16 ነው"), 16.0)
        self.assertEqual(numeric_match("1,000 ብር", "1000"), 1.0)

    def test_amharic_number_words(self):
        self.assertEqual(parse_final_number("ሰባት"), 7.0)
        self.assertEqual(parse_final_number("አሥራ ስድስት"), 16.0)
        self.assertEqual(parse_final_number("ሃያ አምስት"), 25.0)
        self.assertEqual(parse_final_number("ሁለት መቶ"), 200.0)
        self.assertEqual(parse_final_number("ሁለት ነጥብ አምስት"), 2.5)

    def test_ethiopic_numerals(self):
        self.assertEqual(parse_final_number("፯"), 7.0)
        self.assertEqual(parse_final_number("፲፮"), 16.0)
        self.assertEqual(parse_final_number("፻"), 100.0)

    def test_no_number(self):
        self.assertIsNone(parse_final_number("ሰላም"))
        self.assertEqual(numeric_match("ሰላም", "7"), 0.0)


class TestCharNgramF1(unittest.TestCase):
    def test_identical_and_empty(self):
        self.assertAlmostEqual(char_ngram_f1("ሰላም ለዓለም", "ሰላም ለዓለም"), 1.0)
        self.assertEqual(char_ngram_f1("", "ሰላም"), 0.0)

    def test_copying_prompt_is_penalized(self):  # P1 regression
        gold = "አዲስ አበባ"
        copied = ("የኢትዮጵያ ዋና ከተማ የት ናት? በአጭሩ መልስ። አዲስ አበባ "
                  "የኢትዮጵያ ዋና ከተማ አዲስ አበባ ናት።")
        self.assertLess(char_ngram_f1(copied, gold), 0.5)


class TestChecks(unittest.TestCase):
    def test_repetition_strict(self):
        self.assertTrue(check_repetition("ሰላም, ሰላም, ሰላም", "ሰላም", 3))
        self.assertFalse(check_repetition("ሰላም ሰላም ሰላም ሰላም", "ሰላም", 3))
        self.assertFalse(check_repetition("እባክዎ ሰላም, ሰላም, ሰላም", "ሰላም", 3))

    def test_sorted_desc_strict(self):
        self.assertTrue(check_sorted_desc("25, 17, 8, 3", [3, 17, 8, 25]))
        self.assertFalse(check_sorted_desc("25, 17, 8", [3, 17, 8, 25]))
        self.assertFalse(check_sorted_desc("መልስ: 25, 17, 8, 3", [3, 17, 8, 25]))

    def test_amharic_only_and_mcq(self):
        self.assertTrue(check_amharic_only("ውሃ"))
        self.assertFalse(check_amharic_only("water ውሃ"))
        self.assertTrue(check_mcq("A"))
        self.assertFalse(check_mcq("A ወይም B"))

    def test_checks_wired_into_score(self):
        result = score_task("instruction", "ሰላም, ሰላም", "ሰላም, ሰላም, ሰላም",
                            checks=[{"type": "repetition",
                                     "word": "ሰላም", "count": 3}])
        self.assertTrue(result["format_failure"])
        self.assertEqual(result["score"], 0.0)


class TestIntervals(unittest.TestCase):
    def test_wilson(self):
        low, high = wilson_interval(20, 20)
        self.assertLess(low, 1.0)
        self.assertEqual(high, 1.0)

    def test_bootstrap_and_summarize(self):
        low, high = bootstrap_interval([0.2, 0.4, 0.6, 0.8, 1.0])
        self.assertLessEqual(low, 0.6)
        self.assertGreaterEqual(high, 0.6)
        stats = summarize([1.0, 0.0, 1.0])
        self.assertEqual(stats["ci_method"], "wilson")
        self.assertEqual(stats["n"], 3)


class TestScoreTask(unittest.TestCase):
    def test_reasoning_uses_numeric(self):
        result = score_task("reasoning", "60 ብር", "60")
        self.assertEqual(result["scorer"], "numeric_match")
        self.assertEqual(result["score"], 1.0)

    def test_mcq_uses_exact(self):
        result = score_task("proverbs", "A", "A",
                            checks=[{"type": "mcq"}])
        self.assertEqual(result["scorer"], "exact_match")
        self.assertEqual(result["score"], 1.0)

    def test_run_checks_unknown_type_fails(self):
        self.assertEqual(run_checks("x", [{"type": "nope"}]), {"nope": False})


if __name__ == "__main__":
    unittest.main()
