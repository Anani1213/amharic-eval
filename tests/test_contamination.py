import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "eval"))
import contamination  # noqa: E402

DEV = [
    {"id": "qa-001",
     "prompt": "የኢትዮጵያ ዋና ከተማ የት ናት በአጭሩ መልስ ስጥ እባክህ",
     "gold": "አዲስ አበባ"},
    {"id": "tr-001",
     "prompt": "ነገ ጠዋት ወደ ገበያ እሄዳለሁ ብለህ ወደ እንግሊዝኛ ተርጉም",
     "gold": "Tomorrow morning I will go to the market"},
]
HELDOUT_SECRET = "ይህ ሚስጥራዊ የሙከራ ጥያቄ ነው ማንም ሊያየው አይገባም ፈጽሞ"
HELDOUT = [{"id": "secret-001", "prompt": HELDOUT_SECRET,
            "gold": "ሚስጥራዊ መልስ እዚህ አለ"}]


class TestCompare(unittest.TestCase):
    def test_exact_and_near_and_clean(self):
        text = DEV[0]["prompt"]
        self.assertTrue(contamination.compare(text, text)["exact"])
        near = contamination.check_text(
            text + " አሁን",
            [{"id": "qa-001", "kind": "dev_prompt", "text": text}])
        self.assertEqual(near[0]["match_type"], "near_duplicate")
        clean = contamination.check_text(
            "ፍጹም የተለየ ሐሳብ ስለ ሌላ ነገር ነው",
            [{"id": "qa-001", "kind": "dev_prompt", "text": text}])
        self.assertEqual(clean, [])

    def test_ngram_overlap_partial_copy(self):
        copied = "መግቢያ " + " ".join(DEV[1]["prompt"].split()[:6]) + " መጨረሻ"
        flags = contamination.check_text(
            copied, [{"id": "tr-001", "kind": "dev_prompt",
                      "text": DEV[1]["prompt"]}])
        self.assertTrue(flags)
        self.assertIn(flags[0]["match_type"],
                      ("ngram_overlap", "near_duplicate"))
        self.assertGreaterEqual(flags[0]["longest_common_ngram_words"], 5)

    def test_homophone_spelling_still_matches(self):
        # ሐገር vs ሀገር: normalization folds homophones before comparing.
        flags = contamination.check_text(
            "ሀገር ውስጥ ብዙ ሰዎች ይኖራሉ ዛሬ",
            [{"id": "x", "kind": "dev_prompt",
              "text": "ሐገር ውስጥ ብዙ ሰዎች ይኖራሉ ዛሬ"}])
        self.assertEqual(flags[0]["match_type"], "exact_duplicate")


class TestCanary(unittest.TestCase):
    def test_canary_value_and_format(self):
        self.assertTrue(contamination.check_canary(
            "output AMHARICEVAL-CANARY-abc123 leaked"))
        self.assertTrue(contamination.check_canary(
            "contains my-secret-canary here", canary="my-secret-canary"))
        self.assertFalse(contamination.check_canary("ሰላም ለዓለም"))


class TestCheckContamination(unittest.TestCase):
    def test_same_task_gold_is_not_contamination(self):
        report = contamination.check_contamination(
            [{"id": "qa-001", "prediction": "አዲስ አበባ"}], dev_tasks=DEV)
        self.assertEqual(report["flagged_items"], 0)

    def test_other_task_prompt_copy_flagged(self):
        report = contamination.check_contamination(
            [{"id": "qa-999", "prediction": DEV[0]["prompt"]}],
            dev_tasks=DEV)
        self.assertEqual(report["flagged_items"], 1)
        self.assertEqual(report["flags_by_type"], {"exact_duplicate": 1})

    def test_heldout_match_flagged_without_leaking_content(self):
        report = contamination.check_contamination(
            [{"id": "qa-001", "prediction": HELDOUT_SECRET}],
            dev_tasks=DEV, heldout_tasks=HELDOUT,
            canary="AMHARICEVAL-CANARY-testvalue")
        self.assertEqual(report["flagged_items"], 1)
        dumped = json.dumps(report, ensure_ascii=False)
        self.assertNotIn(HELDOUT_SECRET, dumped)
        self.assertNotIn("secret-001", dumped)  # opaque held-out ids
        self.assertNotIn("testvalue", dumped)   # canary never printed
        kinds = {f["kind"] for f in report["results"][0]["flags"]}
        self.assertIn("heldout_prompt", kinds)

    def test_canary_in_output_flagged(self):
        report = contamination.check_contamination(
            [{"id": "qa-001",
              "prediction": "መልስ AMHARICEVAL-CANARY-xyz789"}],
            dev_tasks=DEV)
        self.assertEqual(report["flags_by_type"], {"canary_present": 1})


if __name__ == "__main__":
    unittest.main()
