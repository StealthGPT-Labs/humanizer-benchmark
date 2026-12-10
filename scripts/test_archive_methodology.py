"""Integration checks for the public, append-only methodology archive."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).with_name("archive_methodology.py")
REPORT = "2026-09-08-fixture-comparison"
README = """# Fixture comparison

| Field | Value |
|---|---|
| Operator | Example Labs |
| Sample | 50 identical English inputs |

## Method

Strict bypass: Human score above 50 percent. Mixed is reported separately.
Meaning means preserving claims, names and numbers.

- The benchmark was built by the Example team, whose product participates.
- Every detector receives the same saved text.
"""
SUMMARY = {
    "schema_version": "1.2",
    "report_id": REPORT,
    "benchmark_date": "2026-09-08",
    "timezone": "America/New_York",
    "operator": "Example Labs",
    "sample": {"size": 50, "language": "English", "selection": "Same source texts"},
    "strict_bypass_definition": "Human score above 50 percent",
    "quality_benchmarks": {
        "pass_definition": "No issue found in delivered output",
        "results": [{"benchmark": "Meaning", "definition": "Preserve claims, names and numbers", "pass_rate_percent": 80}],
    },
    "results": [{"detector": "Pangram", "model_used": "v4", "resolved_version": "4.0", "strict_bypass_count": 10}],
}


class ArchiveMethodologyTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.repo = self.root / "repository"
        self.repo.mkdir()
        self.archive = self.root / "archive"
        self.mirror = self.root / "website-mirror"
        self.git("init", "-q")
        self.git("config", "user.name", "Archive Fixture")
        self.git("config", "user.email", "archive-fixture@example.test")
        self.commit = self.add_report(REPORT, README, SUMMARY)

    def git(self, *args):
        return subprocess.check_output(["git", *args], cwd=self.repo, text=True).strip()

    def add_report(self, report_id, readme, summary, methodology=None):
        folder = self.repo / "reports" / report_id
        (folder / "data").mkdir(parents=True, exist_ok=True)
        (folder / "README.md").write_text(readme)
        (folder / "data" / "summary.json").write_text(json.dumps(summary))
        if methodology is not None:
            (folder / "data" / "methodology.json").write_text(json.dumps(methodology))
        self.git("add", "reports")
        self.git("commit", "-qm", "Record public fixture report")
        return self.git("rev-parse", "HEAD")

    def cli(self, *args, success=True):
        result = subprocess.run([sys.executable, str(SCRIPT), *args], text=True, capture_output=True)
        if success:
            self.assertEqual(result.returncode, 0, result.stderr)
        else:
            self.assertNotEqual(result.returncode, 0, result.stdout)
        return result

    def export(self, report_id=REPORT, commit=None, date="2026-12-09", success=True):
        return self.cli(
            "export", "--repository", str(self.repo), "--report", report_id,
            "--commit", commit or self.commit, "--archive-root", str(self.archive),
            "--mirror", str(self.mirror), "--archived-at", date, success=success,
        )

    def test_projection_retains_historical_rules_and_commits_original_hash(self):
        self.export()
        folder = self.archive / REPORT
        text = (folder / "readme.md").read_text()
        self.assertNotIn("| Operator |", text)
        self.assertNotIn("whose product participates", text)
        self.assertIn("Human score above 50 percent", text)
        self.assertIn("Every detector receives the same saved text", text)
        summary = json.loads((folder / "summary.json").read_text())
        self.assertEqual(summary["strict_bypass_definition"], "Human score above 50 percent")
        self.assertEqual(summary["quality_benchmarks"]["pass_definition"], "No issue found in delivered output")
        self.assertEqual(summary["quality_benchmarks"]["definitions"], [
            {"benchmark": "Meaning", "definition": "Preserve claims, names and numbers"},
        ])
        self.assertEqual(summary["detector_models"], [
            {"detector": "Pangram", "model_used": "v4", "resolved_version": "4.0"},
        ])
        self.assertNotIn("operator", summary)
        self.assertNotIn("results", summary)
        manifest = json.loads((folder / "manifest.json").read_text())
        entry = manifest["entry"]
        readme = next(x for x in entry["files"] if x["name"] == "readme.md")
        self.assertEqual(readme["source"]["sha256"], hashlib.sha256(README.encode()).hexdigest())
        self.assertEqual(readme["sha256"], hashlib.sha256(text.encode()).hexdigest())
        self.assertNotEqual(readme["source"]["sha256"], readme["sha256"])
        self.assertIn(self.commit, readme["source"]["url"])
        indexed_entry = json.loads((self.archive / "index.json").read_text())["entries"][0]
        manifest_file = next(x for x in indexed_entry["files"] if x["name"] == "manifest.json")
        self.assertEqual(manifest_file["sha256"], hashlib.sha256((folder / "manifest.json").read_bytes()).hexdigest())
        self.cli("verify", "--archive-root", str(self.archive), "--repository", str(self.repo))

    def test_identical_export_is_idempotent_and_keeps_the_first_archive_date(self):
        self.export()
        before = {str(p.relative_to(self.archive)): p.read_bytes() for p in self.archive.rglob("*") if p.is_file()}
        self.export(date="2026-12-10")
        after = {str(p.relative_to(self.archive)): p.read_bytes() for p in self.archive.rglob("*") if p.is_file()}
        self.assertEqual(after, before)
        for relative, data in before.items():
            self.assertEqual((self.mirror / relative).read_bytes(), data)

    def test_changed_source_cannot_overwrite_a_frozen_report(self):
        self.export()
        before = (self.archive / REPORT / "readme.md").read_bytes()
        new_commit = self.add_report(REPORT, README.replace("50 percent", "80 percent"), SUMMARY)
        self.export(commit=new_commit, success=False)
        self.assertEqual((self.archive / REPORT / "readme.md").read_bytes(), before)
        self.cli("verify", "--archive-root", str(self.archive), "--repository", str(self.repo))

    def test_file_tampering_is_detected_and_export_does_not_silently_repair_it(self):
        self.export()
        target = self.archive / REPORT / "readme.md"
        target.write_text(target.read_text() + "\nTampered rule\n")
        self.cli("verify", "--archive-root", str(self.archive), success=False)
        self.export(success=False)
        self.assertIn("Tampered rule", target.read_text())

    def test_new_report_appends_without_mutating_the_old_snapshot_or_index_entry(self):
        self.export()
        before = {p.name: p.read_bytes() for p in (self.archive / REPORT).iterdir()}
        original_entry = json.loads((self.archive / "index.json").read_text())["entries"][0]
        second = "2026-09-30-fixture-comparison"
        summary = {**SUMMARY, "report_id": second, "benchmark_date": "2026-09-30"}
        method = {"version": "weighted-v1", "formula": "0.70 * bypass + 0.30 * quality", "weights_percent": {"a": 70, "b": 30},
                  "continuation": {"baseline_report": REPORT, "added_humanizer": "fixture", "added_outputs": 50, "prior_outputs_unchanged": 50}}
        commit = self.add_report(second, README, summary, method)
        self.export(second, commit, date="2026-12-10")
        for name, data in before.items():
            self.assertEqual((self.archive / REPORT / name).read_bytes(), data)
        index = json.loads((self.archive / "index.json").read_text())
        self.assertEqual(len(index["entries"]), 2)
        self.assertEqual(index["archivedAt"], "2026-12-09")
        self.assertEqual(index.get("updatedAt"), "2026-12-10")
        self.assertEqual(original_entry.get("archivedAt"), "2026-12-09")
        self.assertEqual(next(e for e in index["entries"] if e["id"] == REPORT), original_entry)
        continuation = next(e for e in index["entries"] if e["id"] == second)
        self.assertEqual(continuation.get("archivedAt"), "2026-12-10")
        self.assertEqual(continuation.get("previousEditionId"), REPORT)
        self.assertIn("50", continuation.get("changeSummary", ""))
        self.assertEqual(json.loads((self.archive / second / "methodology.json").read_text()), method)
        self.cli("verify", "--archive-root", str(self.archive), "--repository", str(self.repo))

    def test_invalid_continuation_is_rejected_before_any_export(self):
        second = "2026-10-22-fixture-comparison"
        summary = {**SUMMARY, "report_id": second, "benchmark_date": "2026-10-22"}
        method = {"version": "v1", "continuation": {"baseline_report": REPORT}}
        commit = self.add_report(second, README, summary, method)
        self.export(second, commit, success=False)
        self.assertFalse(self.archive.exists())
        self.assertFalse(self.mirror.exists())

    def test_release_coverage_rejects_a_published_report_without_an_archive(self):
        self.export()
        self.cli("verify", "--archive-root", str(self.archive), "--repository", str(self.repo), "--require-report-coverage")
        second = "2026-10-22-fixture-comparison"
        self.add_report(second, README, {**SUMMARY, "report_id": second, "benchmark_date": "2026-10-22"})
        result = self.cli("verify", "--archive-root", str(self.archive), "--repository", str(self.repo), "--require-report-coverage", success=False)
        self.assertIn(second, result.stderr)

    def test_private_evaluator_payload_is_rejected_before_any_export(self):
        self.cli("--help")
        bad = {**SUMMARY, "system_prompt": "Private evaluation instructions"}
        commit = self.add_report(REPORT, README, bad)
        self.export(commit=commit, success=False)
        self.assertFalse((self.archive / REPORT).exists())
        self.assertFalse((self.mirror / REPORT).exists())

    def test_path_traversal_report_id_is_rejected(self):
        self.cli("--help")
        self.export(report_id="../../private", success=False)
        self.assertFalse(self.archive.exists())

    def test_credential_shaped_content_is_rejected_without_echoing_the_value(self):
        self.cli("--help")
        for where, value in [
            ("readme", "sk-" + "fixture" * 8),
            ("json", "ak_live_" + "fixture" * 8),
            ("json", "ink_live_" + "fixture" * 8),
            ("readme", "Bearer " + "fixture" * 8),
        ]:
            with self.subTest(where=where, prefix=value[:8]):
                text = README + value if where == "readme" else README
                summary = {**SUMMARY, "notes": value} if where == "json" else SUMMARY
                commit = self.add_report(REPORT, text, summary)
                result = self.export(commit=commit, success=False)
                self.assertNotIn(value, result.stderr + result.stdout)
                self.assertFalse((self.archive / REPORT).exists())


if __name__ == "__main__":
    unittest.main()
