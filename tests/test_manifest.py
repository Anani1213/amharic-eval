"""CLI integration: manifest emission, provider/judge/contamination
wiring, and backwards compatibility of the original run_eval flags.
All runs are mock/dry-run — no network, no keys."""
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "eval"))


def run_cli(args, cwd, env_extra=None):
    env = {k: v for k, v in os.environ.items()
           if not k.endswith("_API_KEY") and k != "HF_TOKEN"}
    env.update(env_extra or {})
    return subprocess.run(
        [sys.executable, str(REPO / "eval" / "run_eval.py"), *args],
        cwd=cwd, env=env, capture_output=True, text=True, timeout=120)


class TestManifestCli(unittest.TestCase):
    def test_dry_run_emits_manifest_with_real_hashes(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = run_cli(["--dry-run"], tmp)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("Overall: 1.000", result.stdout)
            manifest = json.loads(
                (Path(tmp) / "manifest.json").read_text(encoding="utf-8"))
            data = REPO / "data" / "dev.jsonl"
            self.assertEqual(manifest["dataset"]["sha256"],
                             hashlib.sha256(data.read_bytes()).hexdigest())
            self.assertEqual(manifest["dataset"]["n_tasks"], 20)
            self.assertEqual(manifest["config"]["mode"], "dry_run")
            self.assertTrue(manifest["scorer_version"])
            self.assertTrue(manifest["eval_engine_version"])
            self.assertIn("finished_eat", manifest)
            for name, digest in manifest["code_files_sha256"].items():
                actual = hashlib.sha256(
                    (REPO / "eval" / name).read_bytes()).hexdigest()
                self.assertEqual(digest, actual, name)

    def test_no_manifest_and_json_stdout_still_clean(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = run_cli(["--dry-run", "--no-manifest", "--json"], tmp)
            self.assertEqual(result.returncode, 0, result.stderr)
            summary = json.loads(result.stdout)  # stdout is pure JSON
            self.assertEqual(summary["overall"]["mean"], 1.0)
            self.assertIn("manifest", summary)  # embedded even if not filed
            self.assertFalse((Path(tmp) / "manifest.json").exists())

    def test_predictions_mode_backwards_compatible(self):
        with tempfile.TemporaryDirectory() as tmp:
            preds = Path(tmp) / "preds.jsonl"
            tasks = [json.loads(line) for line in
                     (REPO / "data" / "dev.jsonl").read_text(
                         encoding="utf-8").splitlines() if line.strip()]
            preds.write_text("".join(json.dumps(
                {"id": t["id"], "prediction": t["gold"]},
                ensure_ascii=False) + "\n" for t in tasks), encoding="utf-8")
            out = Path(tmp) / "results.json"
            result = run_cli(["--predictions", str(preds),
                              "--json", str(out)], tmp)
            self.assertEqual(result.returncode, 0, result.stderr)
            summary = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(summary["overall"]["mean"], 1.0)
            self.assertEqual(summary["manifest"]["predictions"]["sha256"],
                             hashlib.sha256(preds.read_bytes()).hexdigest())

    def test_mock_provider_judge_and_contamination_end_to_end(self):
        with tempfile.TemporaryDirectory() as tmp:
            preds_out = Path(tmp) / "preds.jsonl"
            out = Path(tmp) / "results.json"
            result = run_cli(
                ["--provider", "mock", "--model", "demo",
                 "--predictions-out", str(preds_out),
                 "--judge-provider", "mock",
                 "--check-contamination",
                 "--json", str(out)], tmp)
            self.assertEqual(result.returncode, 0, result.stderr)
            rows = [json.loads(line) for line in
                    preds_out.read_text(encoding="utf-8").splitlines()]
            self.assertEqual(len(rows), 20)
            self.assertTrue(all(r["dry_run"] and r["raw_output"]
                                for r in rows))
            summary = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(summary["provider_run"]["provider"], "mock")
            self.assertEqual(summary["provider_run"]["errors"], 0)
            self.assertEqual(summary["judge"]["summary"]["n"], 20)
            self.assertEqual(summary["contamination"]["checked"], 20)
            self.assertEqual(summary["manifest"]["config"]["provider"],
                             "mock")
            self.assertEqual(summary["manifest"]["config"]["temperature"],
                             0.0)

    def test_conflicting_modes_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = run_cli(["--dry-run", "--provider", "mock",
                              "--model", "demo"], tmp)
            self.assertNotEqual(result.returncode, 0)
            result = run_cli(["--provider", "mock"], tmp)  # no --model
            self.assertNotEqual(result.returncode, 0)


if __name__ == "__main__":
    unittest.main()
