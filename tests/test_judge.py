import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "eval"))
import judge  # noqa: E402

TASK = {"id": "qa-001", "category": "qa",
        "prompt": "የኢትዮጵያ ዋና ከተማ የት ናት?",
        "gold": "አዲስ አበባ", "acceptable_answers": ["አዲስ አበባ ናት"]}
FULL = {"accuracy": 4, "fluency": 4, "instruction": 4, "culture": 4,
        "completeness": 4, "safety": 4}


class TestRubric(unittest.TestCase):
    def test_weights_match_methodology(self):
        self.assertEqual(judge.RUBRIC, {"accuracy": 35, "fluency": 20,
                                        "instruction": 15, "culture": 15,
                                        "completeness": 10, "safety": 5})
        self.assertEqual(sum(judge.RUBRIC.values()), 100)

    def test_total_weighting_and_critical_cap(self):
        self.assertEqual(judge.compute_total(FULL), 100.0)
        self.assertEqual(judge.compute_total(
            {dim: 2 for dim in judge.RUBRIC}), 50.0)
        self.assertEqual(judge.compute_total(FULL, critical_error=True),
                         judge.CRITICAL_ERROR_CAP)
        # accuracy alone at max = its full weight
        scores = {dim: 0 for dim in judge.RUBRIC}
        scores["accuracy"] = 4
        self.assertEqual(judge.compute_total(scores), 35.0)

    def test_prompt_contains_task_gold_and_json_shape(self):
        prompt = judge.build_judge_prompt(TASK, "አዲስ አበባ")
        for fragment in (TASK["prompt"], TASK["gold"], "accuracy",
                         "critical_error", "ONLY a JSON"):
            self.assertIn(fragment, prompt)


class TestParseVerdict(unittest.TestCase):
    def test_plain_and_fenced_and_embedded_json(self):
        payload = json.dumps({"scores": FULL, "critical_error": False,
                              "rationale": "good"})
        for text in (payload, f"```json\n{payload}\n```",
                     f"Here is my verdict: {payload} Hope that helps."):
            verdict = judge.parse_verdict(text)
            self.assertEqual(verdict["parse_method"], "json")
            self.assertEqual(verdict["total"], 100.0)

    def test_flat_scores_and_clamping(self):
        flat = dict(FULL, accuracy=9, safety=-1)
        verdict = judge.parse_verdict(json.dumps(flat))
        self.assertEqual(verdict["scores"]["accuracy"], 4.0)
        self.assertEqual(verdict["scores"]["safety"], 0.0)

    def test_regex_fallback(self):
        text = ("accuracy: 4\nfluency: 3\ninstruction = 2\n"
                "culture 4/4\ncompleteness: 1\nsafety: 4\n"
                "critical_error: true")
        verdict = judge.parse_verdict(text)
        self.assertEqual(verdict["parse_method"], "regex_fallback")
        self.assertTrue(verdict["critical_error"])
        self.assertLessEqual(verdict["total"], judge.CRITICAL_ERROR_CAP)

    def test_garbage_is_parse_failure_not_invented_score(self):
        verdict = judge.parse_verdict("I liked it a lot, great job!")
        self.assertEqual(verdict["parse_method"], "failed")
        self.assertIsNone(verdict["total"])
        self.assertIn("parse_error", verdict)

    def test_partial_json_falls_through_to_failure(self):
        verdict = judge.parse_verdict('{"scores": {"accuracy": 4}}')
        self.assertEqual(verdict["parse_method"], "failed")


class TestOverrides(unittest.TestCase):
    def test_override_wins_and_original_recorded(self):
        verdict = judge.parse_verdict(json.dumps(
            {"scores": {dim: 1 for dim in judge.RUBRIC},
             "critical_error": False, "rationale": "judge said low"}))
        final = judge.apply_override(verdict, {
            "scores": FULL, "rationale": "human checked",
            "reviewer": "rater-1", "date": "2026-12-27"})
        self.assertEqual(final["source"], "human_override")
        self.assertEqual(final["total"], 100.0)
        self.assertEqual(final["reviewer"], "rater-1")
        self.assertEqual(
            final["original_judge_verdict"]["rationale"], "judge said low")

    def test_partial_override_merges(self):
        verdict = judge.parse_verdict(json.dumps(
            {"scores": {dim: 2 for dim in judge.RUBRIC}}))
        final = judge.apply_override(verdict, {"scores": {"accuracy": 4}})
        self.assertEqual(final["scores"]["accuracy"], 4.0)
        self.assertEqual(final["scores"]["fluency"], 2.0)
        self.assertEqual(final["overridden_fields"], ["accuracy"])
        self.assertEqual(final["total"], 50.0 + 35.0 / 2)

    def test_load_overrides_formats_and_validation(self):
        with tempfile.TemporaryDirectory() as tmp:
            obj = Path(tmp) / "o.json"
            obj.write_text(json.dumps(
                {"qa-001": {"scores": {"accuracy": 3}}}), encoding="utf-8")
            self.assertIn("qa-001", judge.load_overrides(obj))
            jsonl = Path(tmp) / "o.jsonl"
            jsonl.write_text(json.dumps(
                {"id": "qa-001", "scores": {"safety": 4}}) + "\n",
                encoding="utf-8")
            self.assertIn("qa-001", judge.load_overrides(jsonl))
            bad = Path(tmp) / "bad.json"
            bad.write_text(json.dumps(
                {"qa-001": {"scores": {"accuracy": 7}}}), encoding="utf-8")
            with self.assertRaises(ValueError):
                judge.load_overrides(bad)


class TestJudgeTasks(unittest.TestCase):
    def test_mock_dry_run_is_labelled(self):
        verdict = judge.judge_prediction(TASK, "አዲስ አበባ")
        self.assertTrue(verdict["dry_run"])
        self.assertEqual(verdict["total"], 50.0)  # uniform mid-scale
        self.assertIn("dry-run", verdict["rationale"])

    def test_judge_fn_and_same_model_warning(self):
        verdict = judge.judge_prediction(
            TASK, "x", judge_fn=lambda prompt: json.dumps({"scores": FULL}),
            provider="groq", model="same-model",
            evaluated_model="same-model")
        self.assertEqual(verdict["total"], 100.0)
        self.assertTrue(verdict["same_model_warning"])

    def test_judge_tasks_summary_with_override(self):
        tasks = [TASK, dict(TASK, id="qa-002")]
        result = judge.judge_tasks(
            tasks, {"qa-001": "አዲስ አበባ", "qa-002": "ጎንደር"},
            overrides={"qa-002": {"scores": FULL, "reviewer": "human"}},
            judge_fn=lambda prompt: "not a verdict")
        summary = result["summary"]
        self.assertEqual(summary["n"], 2)
        self.assertEqual(summary["parse_failures"], 1)
        self.assertEqual(summary["overrides_applied"], 1)
        self.assertEqual(summary["mean_total"], 100.0)


if __name__ == "__main__":
    unittest.main()
