"""Recalculate the December comparison from the public commitments and score rows."""
from collections import Counter, defaultdict
import csv
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "reports/2026-12/data"
CURRENT = ROOT / "reports/2026-12-19-ecogpt-comparison/data"


def rows(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def load(path):
    return json.loads(path.read_bytes())


def score(row, field):
    return Fraction(**row[field])


def strict_pass(row, detector):
    verdict = row[f"{detector}_verdict"]
    if detector == "winston":
        return Fraction(row["winston_human_score"]) >= 80
    if detector == "zerogpt":
        return verdict in ("Your Text is Human Written", "Your Text is Most Likely Human written")
    return verdict == ("Human" if detector == "pangram" else "human")


WEB = ROOT / "reports/2026-12-29-detectorproof-web-recheck/data"
ADDITION = ROOT / "reports/2026-12-28-detectorproof-comparison/data"


class DecemberComparison(unittest.TestCase):
    def test_original_edition_preserved(self):
        for name in ("source-commitments.csv", "finalist-preference-by-judge.csv", "judge-consistency.csv"):
            self.assertEqual((BASE / name).read_bytes(), (CURRENT / name).read_bytes())
        for name in ("scores.csv", "output-commitments.csv"):
            self.assertTrue((CURRENT / name).read_bytes().startswith((BASE / name).read_bytes()))
        prior, followup = [load(folder / "methodology.json") for folder in (BASE, CURRENT)]
        for key in prior.keys() - {"report_id", "revision_commitments"}:
            self.assertEqual(prior[key], followup[key])
        n = len(prior["revision_commitments"])
        self.assertEqual(prior["revision_commitments"], followup["revision_commitments"][:n])
        self.assertEqual(followup["continuation"]["baseline_report"], "2026-12")

    def test_file_commitments(self):
        for folder in (BASE, CURRENT, ADDITION, WEB):
            release = load(folder / "release-manifest.json")
            summary = load(folder / "summary.json")
            self.assertEqual(summary["coverage"], release["coverage"])
            tree = sha256()
            for name, digest in sorted(release["files"].items()):
                data = (folder / name).read_bytes()
                self.assertEqual(len(data), digest["bytes"])
                self.assertEqual(sha256(data).hexdigest(), digest["sha256"])
                tree.update(f"{name}\0{digest['sha256']}\n".encode())
            self.assertEqual(tree.hexdigest(), release["file_tree_sha256"])
        digest = sha256((CURRENT / "release-manifest.json").read_bytes()).hexdigest()
        self.assertEqual(digest, load(CURRENT / "summary.json")["release_manifest_sha256"])

    def test_detectorproof_addition(self):
        for name in ("scores.csv", "output-commitments.csv"):
            self.assertTrue((ADDITION / name).read_bytes().startswith((CURRENT / name).read_bytes()))
        for name in ("source-commitments.csv", "finalist-preference-by-judge.csv", "judge-consistency.csv"):
            self.assertEqual((CURRENT / name).read_bytes(), (ADDITION / name).read_bytes())
        manifest = load(ADDITION / "summary.json")
        self.assertEqual(manifest["release_manifest_sha256"], sha256((ADDITION / "release-manifest.json").read_bytes()).hexdigest())
        prior = {row["humanizer_id"]: row for row in load(CURRENT / "final-leaderboard-exact.json")}
        for row in load(ADDITION / "final-leaderboard-exact.json"):
            if row["humanizer_id"] == "detectorproof":
                self.assertEqual(row["final_rank"], 2)
                self.assertEqual(score(row, "final_overall_score"), Fraction("91.424"))
                self.assertIsNone(row["preference_share_pct"])
                continue
            old = prior.pop(row["humanizer_id"])
            for key in old.keys() - {"final_rank", "base_overall_rank", "rank_change", "quality_rank"}:
                self.assertEqual(old[key], row[key])
        self.assertFalse(prior)
        self.check_scores(ADDITION, 25, 765582)

    def test_web_recheck(self):
        for name in ("source-commitments.csv", "finalist-preference-by-judge.csv", "judge-consistency.csv"):
            self.assertEqual((WEB / name).read_bytes(), (ADDITION / name).read_bytes())
        for name in ("scores.csv", "output-commitments.csv"):
            self.assertTrue((WEB / name).read_bytes().startswith((CURRENT / name).read_bytes()))
        self.assertEqual(load(WEB / "summary.json")["release_manifest_sha256"],
                         sha256((WEB / "release-manifest.json").read_bytes()).hexdigest())
        dp = load(WEB / "final-leaderboard-exact.json")[5]
        self.assertEqual(dp["humanizer_id"], "detectorproof")
        self.assertEqual(score(dp, "final_overall_score"), Fraction("74.50"))
        self.assertIsNone(dp["preference_share_pct"])
        self.assertEqual(dp["weighted_strict_bypass_pct"], "79.00")
        self.assertEqual(dp["quality_score"], "64.00")
        self.check_scores(WEB, 25, 765098)

    def test_public_scores(self):
        self.check_scores(CURRENT, 24, 735925)

    def check_scores(self, folder, size, words):
        methods = load(folder / "methodology.json")
        detectors = methods["detector_weights_percent"]
        quality = methods["quality_weights_percent"]
        sources = {r["sample_id"]: r for r in rows(folder / "source-commitments.csv")}
        self.assertEqual(set(sources), {f"sample_{n:03d}" for n in range(1, 51)})
        scores = rows(folder / "scores.csv")
        commitments = rows(folder / "output-commitments.csv")
        self.assertEqual(len(scores), size * 50)
        self.assertEqual(len(commitments), len(scores))
        self.assertEqual(sum(int(r["output_words"]) for r in scores), words)
        evaluated = defaultdict(set)
        bypass, writing, passes = Counter(), Counter(), Counter()
        for row, commitment in zip(scores, commitments):
            vendor, sample = row["humanizer_id"], row["sample_id"]
            self.assertNotIn(sample, evaluated[vendor])
            evaluated[vendor].add(sample)
            self.assertEqual({k: row[k] for k in commitment}, commitment)
            self.assertEqual(row["source_sha256"], sources[sample]["sha256"])
            self.assertEqual(row["source_words"], sources[sample]["words"])
            self.assertRegex(row["output_sha256"], r"^[0-9a-f]{64}$")
            self.assertEqual(row["valid_judge_reports"], "3")
            points = 0
            for detector, weight in detectors.items():
                ok = strict_pass(row, detector)
                self.assertEqual(row[f"{detector}_strict_human"], str(ok))
                points += weight * ok
            grade = Fraction(sum(int(row[k]) * w for k, w in quality.items()), 100)
            self.assertEqual(points, Fraction(row["weighted_strict_bypass_pct"]))
            self.assertEqual(grade, Fraction(row["quality_score"]))
            self.assertEqual((points * 7 + grade * 3) / 10, Fraction(row["base_overall_score"]))
            bypass[vendor] += points
            writing[vendor] += grade
            passes[vendor] += points == 100
        self.assertEqual(len(evaluated), size)
        for compared in evaluated.values():
            self.assertEqual(compared, set(sources))
        self.assertEqual(passes["ecogpt"], 16)
        self.assertEqual(sum(n > bypass["ecogpt"] for n in bypass.values()) + 1, 5 + (folder == ADDITION))
        self.assertEqual(sum(n > writing["ecogpt"] for n in writing.values()) + 1, 3 + (folder == ADDITION))
        self.assertEqual(bypass["ecogpt"], 79 * 50)
        self.assertEqual(writing["ecogpt"], 75 * 50)
        credits = {r["humanizer_id"]: Fraction(r["fractional_vote_credits"])
                   for r in rows(folder / "finalist-preference-by-judge.csv") if r["judge"] == "all_judges"}
        self.assertEqual(sum(credits.values()), 450)
        base = {k: (7 * bypass[k] + 3 * writing[k]) / 500 for k in evaluated}
        original = {k: v for k, v in base.items() if k not in {"detectorproof", "ecogpt"}}
        self.assertEqual(set(credits), set(sorted(original, key=original.get, reverse=True)[:3]))
        if folder == WEB:
            self.assertEqual(passes["detectorproof"], 7)
        if folder == ADDITION:
            self.assertEqual(passes["detectorproof"], 36)
            self.assertEqual(base["detectorproof"], max(base.values()))
        exact = load(folder / "final-leaderboard-exact.json")
        leaderboard = rows(folder / "final-leaderboard.csv")
        self.assertEqual(len(exact), len(leaderboard))
        totals = {k: base[k] + Fraction(credits.get(k, 0), 90) for k in evaluated}
        self.assertEqual([r["humanizer_id"] for r in exact], sorted(evaluated, key=totals.get, reverse=True))
        for position, (record, display) in enumerate(zip(exact, leaderboard), 1):
            vendor = record["humanizer_id"]
            bonus = Fraction(credits.get(vendor, 0), 90)
            self.assertEqual(vendor, display["humanizer_id"])
            self.assertEqual(Fraction(display["weighted_strict_bypass_pct"]), Fraction(bypass[vendor], 50))
            self.assertEqual(Fraction(display["quality_score"]), writing[vendor] / 50)
            self.assertEqual(int(display["quality_rank"]), 1 + sum(n > writing[vendor] for n in writing.values()))
            self.assertEqual(score(record, "base_overall_score"), base[vendor])
            self.assertEqual(score(record, "preference_bonus_applied"), bonus)
            self.assertEqual(score(record, "final_overall_score"), base[vendor] + bonus)
            self.assertEqual(record["final_rank"], position)
            self.assertEqual(int(display["final_rank"]), position)
            self.assertEqual(Fraction(display["final_overall_score"]), round(base[vendor] + bonus, 2))
        self.assertEqual(leaderboard[3 + (folder == ADDITION)]["humanizer_id"], "ecogpt")
        self.assertEqual(leaderboard[3 + (folder == ADDITION)]["final_overall_score"], "77.80")


if __name__ == "__main__":
    unittest.main()
