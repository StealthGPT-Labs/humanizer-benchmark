"""Check a maintainer's December score export against one verified submission.

The CSV contains normalized medians and document verdicts. The reviewer still
checks the underlying judge reports and section-level evidence privately.
"""
import csv
import json
import re
from collections import Counter
from decimal import Decimal
from fractions import Fraction
from functools import lru_cache
from pathlib import Path
from typing import TextIO

DATA = Path(__file__).resolve().parents[1] / "reports/2026-12-19-ecogpt-comparison/data"
BINARY = {"factual_consistency", "grammar_syntax", "hallucination_free"}
ZERO_HUMAN = {"Your Text is Human Written", "Your Text is Most Likely Human written"}


@lru_cache(maxsize=1)
def _reference():
    """Use the accepted model IDs and verdict vocabulary of the pinned report."""
    rules = json.loads((DATA / "methodology.json").read_bytes())
    with (DATA / "source-commitments.csv").open(newline="", encoding="utf-8") as f:
        sources = {r["sample_id"]: r for r in csv.DictReader(f)}
    allowed = {key: set() for key in rules["detector_weights_percent"]}
    with (DATA / "scores.csv").open(newline="", encoding="utf-8") as f:
        reference = csv.DictReader(f)
        for row in reference:
            for key, labels in allowed.items():
                labels.add((row[key + "_returned_model"], row[key + "_verdict"]))
    board = json.loads((DATA / "final-leaderboard-exact.json").read_bytes())
    ranked = sorted((Fraction(**e["base_overall_score"]) for e in board), reverse=True)
    cutoff = ranked[rules["blind_preference"]["finalists"] - 1]
    return rules, sources, reference.fieldnames, allowed, cutoff


def _points(row, key):
    raw = row[key]
    if not re.fullmatch(r"[0-9]{1,3}(?:\.[0-9]{1,32})?(?:[Ee][+-]?[0-9]{1,3})?", raw):
        raise ValueError(f"Invalid score for {key}")
    value = Decimal(raw)
    if value > 100:
        raise ValueError(f"Out-of-range score for {key}")
    return value


def _strict(row, key, allowed):
    verdict = row[key + "_verdict"]
    if (row[key + "_returned_model"], verdict) not in allowed:
        raise ValueError(f"Unknown December model or verdict for {key}")
    score = _points(row, key + "_human_score")
    if key == "winston":
        passed = score >= 80
    elif key == "zerogpt":
        passed = verdict in ZERO_HUMAN
    else:
        passed = verdict == ("Human" if key == "pangram" else "human")
    if key == "copyleaks" and passed and score != 100:
        raise ValueError("Copyleaks human verdict requires a fully human summary")
    if row[key + "_strict_human"] != str(passed):
        raise ValueError(f"Strict verdict mismatch for {key}")
    return passed


def _write_report(report, rows, detectors, metrics):
    """Project only checked fields. Never copy arbitrary contributor metadata."""
    columns = [
        "sample_id", "source_sha256", "output_sha256", "detectors_passed",
        "all_seven_passed", "weighted_strict_bypass_pct", "quality_score", "base_overall_score",
        *(f"{d}_{key}" for d in detectors
          for key in ("returned_model", "human_score", "verdict", "strict_human")),
        *metrics,
    ]
    writer = csv.writer(report)
    writer.writerow(columns)
    for row in sorted(rows, key=lambda r: r["sample_id"]):
        values = [row[k] for k in columns]
        if any(v.lstrip().startswith(("=", "+", "-", "@")) or not v.isprintable() for v in values):
            raise ValueError("Unsafe spreadsheet value in results")
        writer.writerow(values)


def review_scores(manifest: dict, path: Path, *, report: TextIO | None = None) -> dict:
    """Recompute the base result only. A cutoff tie requires reviewer attention."""
    rules, sources, fields, allowed, cutoff = _reference()
    detectors = rules["detector_weights_percent"]
    metrics = rules["quality_weights_percent"]
    weights = rules["base_score_weights_percent"]
    pairs = {p["sample_id"]: p for p in manifest["pairs"]}
    count = len(sources)
    if len(manifest["pairs"]) != count or pairs.keys() != sources.keys():
        raise ValueError("Expected exactly the 50 frozen sample IDs")

    passes = Counter()
    grades = Counter()
    all_seven = 0
    checked = []
    try:
        with path.open(encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f, strict=True)
            if reader.fieldnames != fields:
                raise ValueError("Use the exact December scores.csv header")
            for row in reader:
                sample = row["sample_id"]
                if None in row or None in row.values() or sample not in pairs:
                    raise ValueError("Malformed score row, duplicate or unknown sample")
                source, pair = sources[sample], pairs.pop(sample)
                expected = {
                    "record_id": f"{manifest['slug']}--{sample}",
                    "humanizer_id": manifest["slug"], "humanizer": manifest["name"],
                    "source_sha256": source["sha256"], "source_words": source["words"],
                    "output_sha256": pair["output_sha256"], "output_words": str(pair["output_words"]),
                    "valid_judge_reports": str(len(rules["quality_models"])),
                }
                if pair["source_sha256"] != source["sha256"] or any(row[k] != v for k, v in expected.items()):
                    raise ValueError(f"{sample}: identity, text commitment, length or judge count mismatch")
                if row["winston_paraphrase_detected"] not in ("True", "False"):
                    raise ValueError(f"{sample}: invalid Winston diagnostic")

                bypass, quality, hits = 0, Decimal(0), 0
                for key, weight in detectors.items():
                    passed = _strict(row, key, allowed[key])
                    passes[key] += passed
                    hits += passed
                    bypass += weight * passed
                all_seven += hits == len(detectors)
                for key, weight in metrics.items():
                    if row[key] not in (("0", "100") if key in BINARY else ("20", "40", "60", "80", "100")):
                        raise ValueError(f"{sample}: invalid normalized median for {key}")
                    grades[key] += int(row[key])
                    quality += Decimal(row[key]) * weight / 100
                base = (bypass * weights["weighted_bypass"] + quality * weights["quality"]) / 100
                if (_points(row, "weighted_strict_bypass_pct"), _points(row, "quality_score"),
                    _points(row, "base_overall_score")) != (bypass, quality, base):
                    raise ValueError(f"{sample}: score totals do not match the December rules")
                if report is not None:
                    checked.append(dict(row, detectors_passed=str(hits), all_seven_passed=str(hits == len(detectors))))
    except csv.Error as error:
        raise ValueError("Malformed CSV") from error
    if pairs:
        raise ValueError("Missing scored samples")
    if report is not None:
        _write_report(report, checked, detectors, metrics)

    bypass_mean = Fraction(sum(passes[k] * w for k, w in detectors.items()), count)
    quality_mean = Fraction(sum(grades[k] * w for k, w in metrics.items()), 100 * count)
    base_mean = (bypass_mean * weights["weighted_bypass"] + quality_mean * weights["quality"]) / 100
    return {
        "humanizer_id": manifest["slug"], "outputs": count,
        "strict_passes": dict(passes), "all_seven_passes": all_seven,
        "weighted_strict_bypass_pct": float(bypass_mean),
        "quality_metrics": {k: total / count for k, total in grades.items()},
        "quality_score": float(quality_mean), "base_overall_score": float(base_mean),
        "finalist_cutoff": float(cutoff), "needs_blind_preference_review": base_mean >= cutoff,
    }
