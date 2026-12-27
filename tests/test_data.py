import json
import sys
import unicodedata
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts"))
from validate_data import validate  # noqa: E402

CATEGORIES = {"translation", "qa", "summarization", "proverbs",
              "reasoning", "instruction", "code-switching"}
FIELDS = {"id", "category", "difficulty", "register", "prompt", "gold",
          "acceptable_answers", "checks", "source", "license"}


class TestDevData(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        lines = (REPO / "data" / "dev.jsonl").read_text(
            encoding="utf-8").splitlines()
        cls.rows = [json.loads(line) for line in lines if line.strip()]
        cls.by_id = {r["id"]: r for r in cls.rows}

    def test_twenty_tasks_all_categories(self):
        self.assertEqual(len(self.rows), 20)
        self.assertEqual({r["category"] for r in self.rows}, CATEGORIES)

    def test_schema_and_nfc(self):
        for row in self.rows:
            self.assertEqual(set(row), FIELDS)
            self.assertEqual(row["license"], "CC-BY-4.0")
            for field in ("prompt", "gold"):
                self.assertEqual(unicodedata.normalize("NFC", row[field]),
                                 row[field])

    def test_validator_passes(self):
        self.assertEqual(validate(REPO / "data" / "dev.jsonl"), [])

    def test_audit_data_fixes(self):
        self.assertNotIn("በአንድ ቃል", self.by_id["qa-001"]["prompt"])
        self.assertIn("እንዴት ነሽ", self.by_id["cs-001"]["gold"])
        self.assertIn("ለመግዛት", self.by_id["sum-001"]["gold"])
        self.assertIn("ቢጮህ", self.by_id["prov-003"]["prompt"])
        self.assertIn("D)", self.by_id["prov-003"]["prompt"])
        self.assertIn("will not", self.by_id["tr-003"]["gold"])
        self.assertEqual(self.by_id["tr-002"]["register"], "formal-polite")
        self.assertIn("ለራሷ ምንም", self.by_id["rea-002"]["prompt"])


if __name__ == "__main__":
    unittest.main()
