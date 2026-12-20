"""Exercise contributor and historical scoring using public score records."""
import csv
import io
import json
import tempfile
import unittest
from collections import defaultdict
from fractions import Fraction
from pathlib import Path

if __package__:
    from .submission_scores import DATA, evidence_columns, review_scores, score_evidence
else:
    from submission_scores import DATA, evidence_columns, review_scores, score_evidence


class ReviewerScores(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = defaultdict(list)
        with (DATA / "scores.csv").open(encoding="utf-8", newline="") as stream:
            for row in csv.DictReader(stream):
                cls.rows[row["humanizer_id"]].append(row)

    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.csv = Path(work.name) / "reviewer.csv"

    def manifest(self, slug="ecogpt"):
        rows = self.rows[slug]
        fields = ("sample_id", "source_sha256", "output_sha256")
        return {"name": rows[0]["humanizer"], "slug": slug, "pairs": [
            {**{key: r[key] for key in fields}, "output_words": int(r["output_words"])}
            for r in rows
        ]}

    def export(self, rows):
        with self.csv.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=rows[0])
            writer.writeheader()
            writer.writerows(rows)

    def evidence(self):
        # Synthetic judge observations repeat the published medians. No private reports.
        columns = evidence_columns()
        self.assertEqual(len(set(columns)), 49)
        return [
            {key: ("True" if key == "copyleaks_all_sections_human"
                   else row[key.split("_", 2)[2]] if key.startswith("judge_") else row[key])
             for key in columns}
            for row in self.rows["ecogpt"]
        ]

    def test_contributor_reproduces_december_ecogpt_export(self):
        historical, computed = io.StringIO(), io.StringIO()
        self.export(self.rows["ecogpt"])
        original = review_scores(self.manifest(), self.csv, report=historical)
        result = score_evidence(self.manifest(), self.evidence(), report=computed)
        self.assertEqual(result, original)
        self.assertEqual(computed.getvalue(), historical.getvalue())
        self.assertEqual(result["base_overall_score"], 77.80)

    def test_recompute_independent_medians_and_detector_flags(self):
        rows = self.evidence()
        rows[0].update(judge_1_readability="20", judge_2_readability="100", judge_3_readability="40",
                       judge_1_grammar_syntax="0", judge_2_grammar_syntax="0",
                       winston_human_score="79.99", zerogpt_verdict="Your Text is Most Likely Human written")
        report = io.StringIO()
        score_evidence(self.manifest(), rows, report=report)
        report.seek(0)
        first = next(csv.DictReader(report))
        self.assertEqual(first["readability"], "40")
        self.assertEqual(first["grammar_syntax"], "0")
        self.assertEqual(first["winston_strict_human"], "False")
        self.assertEqual(first["zerogpt_strict_human"], "True")
        self.assertEqual(first["detectors_passed"], "5")
        self.assertEqual(first["weighted_strict_bypass_pct"], "75.00")
        self.assertEqual(first["quality_score"], "62.00")
        self.assertEqual(first["base_overall_score"], "71.100")

    def test_invalid_evidence_leaves_report_empty(self):
        rows = self.evidence()
        invalid = [rows[:-1], rows + rows[:1], rows[::-1], rows[:-1] + rows[:1],
                   rows[:-1] + [{k: v for k, v in rows[-1].items() if k != "judge_3_completeness"}]]
        for field, value in {
            "source_sha256": "f" * 64, "output_sha256": "f" * 64,
            "judge_1_meaning": "80.0", "judge_2_structure": "0", "judge_3_factual_consistency": "20",
            "judge_1_readability": 80, "copyleaks_all_sections_human": "False", "copyleaks_human_score": "0",
            "winston_human_score": "NaN", "winston_verdict": "human", "pangram_verdict": "human",
            "gptzero_returned_model": "latest", "originality_returned_model": "model-5.0-max",
            "zerogpt_human_score": "=2+2", "wasitaigenerated_human_score": "101",
            "quality_score": "100", "strict_human": "True", "input_text": "private"
        }.items():
            invalid.append(rows[:-1] + [{**rows[-1], field: value}])
        for i, candidate in enumerate(invalid):
            with self.subTest(case=i):
                report = io.StringIO()
                with self.assertRaises(ValueError):
                    score_evidence(self.manifest(), candidate, report=report)
                self.assertEqual(report.getvalue(), "")

    def test_published_rows_and_exact_threshold(self):
        board = json.loads((DATA / "final-leaderboard-exact.json").read_bytes())
        for published in board:
            slug = published["humanizer_id"]
            with self.subTest(slug=slug):
                self.export(self.rows[slug][::-1])
                result = review_scores(self.manifest(slug), self.csv)
                self.assertEqual(result["base_overall_score"], float(Fraction(**published["base_overall_score"])))
                self.assertEqual(result["finalist_cutoff"], 79.802)
                self.assertEqual(result["needs_blind_preference_review"], slug in {"stealth", "writehuman", "phrasly"})
                self.assertNotIn("final_overall_score", result)
                if slug == "ecogpt":
                    self.assertEqual(result["all_seven_passes"], 16)
                    self.assertEqual(result["strict_passes"]["originality"], 22)
                    self.assertEqual(result["quality_metrics"]["grammar_syntax"], 72)
                    self.assertEqual(result["quality_score"], 75)
                    self.assertEqual(result["weighted_strict_bypass_pct"], 79)

    def test_incomplete_duplicate_and_extra_column(self):
        sample = self.rows["ecogpt"]
        for rows in [sample[:-1], sample[:-1] + sample[:1], sample + sample[:1],
                     [dict(sample[0], extra="")] + sample[1:]]:
            self.export(rows)
            with self.assertRaises(ValueError):
                review_scores(self.manifest(), self.csv)

    def test_report_only_contains_checked_contributor_columns(self):
        rows = [dict(row, humanizer="=UNTRUSTED()") for row in self.rows["ecogpt"]]
        doc = dict(self.manifest(), name="=UNTRUSTED()")
        self.export(rows[::-1])
        report = io.StringIO()
        review_scores(doc, self.csv, report=report)
        self.assertNotIn("UNTRUSTED", report.getvalue())
        report.seek(0)
        result = csv.DictReader(report)
        detectors = ("pangram", "gptzero", "originality", "copyleaks", "winston", "zerogpt", "wasitaigenerated")
        expected = [
            "sample_id", "source_sha256", "output_sha256", "detectors_passed",
            "all_seven_passed", "weighted_strict_bypass_pct", "quality_score", "base_overall_score",
            *(f"{d}_{field}" for d in detectors
              for field in ("returned_model", "human_score", "verdict", "strict_human")),
            "readability", "meaning", "structure", "factual_consistency",
            "completeness", "grammar_syntax", "hallucination_free", "stance_preservation",
        ]
        self.assertEqual(result.fieldnames, expected)
        for original, saved in zip(rows, result, strict=True):
            for key in expected:
                if key in original:
                    self.assertEqual(saved[key], original[key])
            self.assertFalse(any(v.startswith(("=", "+", "-", "@")) for v in saved.values()))

    def test_reject_one_inconsistent_field(self):
        rows = self.rows["ecogpt"]
        for field, value in {
            "record_id": "elsewhere", "sample_id": "sample_051", "humanizer": "Another",
            "humanizer_id": "other", "output_sha256": "0"*64, "source_sha256": "1"*64,
            "output_words": "999", "source_words": "999", "valid_judge_reports": "2",
            "quality_score": "0", "weighted_strict_bypass_pct": "0", "base_overall_score": "0",
            "winston_human_score": "79.99", "winston_paraphrase_detected": "",
            "gptzero_human_score": "NaN", "pangram_human_score": "101",
            "copyleaks_human_score": "99", "originality_returned_model": "model-5.0-max",
            "gptzero_verdict": "unavailable", "zerogpt_strict_human": "False",
            "factual_consistency": "80", "grammar_syntax": "50", "meaning": "0"
        }.items():
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.export([{**rows[0], field: value}] + rows[1:])
                review_scores(self.manifest(), self.csv)

    def test_winston_boundary_and_independent_diagnostic(self):
        rows = self.rows["ecogpt"]
        self.export([dict(rows[0], winston_human_score="80", winston_paraphrase_detected="True")] + rows[1:])
        self.assertEqual(review_scores(self.manifest(), self.csv)["strict_passes"]["winston"], 49)
