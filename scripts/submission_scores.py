"""Recalculate December results from contributor evidence or historical exports."""
import csv
import json
import re
from decimal import Decimal
from fractions import Fraction
from functools import lru_cache
from pathlib import Path
from statistics import median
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
    values = [[row[k] for k in columns] for row in sorted(rows, key=lambda r: r["sample_id"])]
    if any(v.lstrip().startswith(("=", "+", "-", "@")) or not v.isprintable() for line in values for v in line):
        raise ValueError("Unsafe spreadsheet value in results")
    writer = csv.writer(report)
    writer.writerow(columns)
    writer.writerows(values)


def evidence_columns() -> list[str]:
    """The contributor CSV contains observations, never self-calculated scores."""
    rules = _reference()[0]
    return [
        "sample_id", "source_sha256", "output_sha256",
        *(f"{d}_{suffix}" for d in rules["detector_weights_percent"]
          for suffix in ("returned_model", "human_score", "verdict")),
        "copyleaks_all_sections_human",
        *(f"judge_{i}_{key}" for i in range(1, len(rules["quality_models"]) + 1)
          for key in rules["quality_weights_percent"]),
    ]


def _grade(key, value, label):
    choices = ("0", "100") if key in BINARY else ("20", "40", "60", "80", "100")
    if value not in choices:
        raise ValueError(f"{label}: invalid normalized grade for {key}")
    return int(value)


def _derive(row, rules, allowed):
    """Derive the strict flags and the three score columns from normalized data."""
    weights = rules["base_score_weights_percent"]
    detectors = rules["detector_weights_percent"]
    metrics = rules["quality_weights_percent"]
    passed = {key: _strict(row, key, allowed[key]) for key in detectors}
    hits = sum(passed.values())
    bypass = sum(weight for key, weight in detectors.items() if passed[key])
    quality = sum(Decimal(row[key]) * weight for key, weight in metrics.items()) / 100
    base = (bypass * weights["weighted_bypass"] + quality * weights["quality"]) / 100
    return {
        **{key + "_strict_human": str(ok) for key, ok in passed.items()},
        "detectors_passed": str(hits), "all_seven_passed": str(hits == len(detectors)),
        "weighted_strict_bypass_pct": f"{bypass:.2f}", "quality_score": f"{quality:.2f}",
        "base_overall_score": f"{base:.3f}",
    }


def _summarize(manifest, checked, report):
    rules, _, _, _, cutoff = _reference()
    detectors = rules["detector_weights_percent"]
    metrics = rules["quality_weights_percent"]
    count = len(checked)
    def mean(key):
        return sum(Fraction(row[key]) for row in checked) / count

    base_mean = mean("base_overall_score")
    result = {
        "humanizer_id": manifest["slug"], "outputs": count,
        "strict_passes": {k: sum(r[k + "_strict_human"] == "True" for r in checked) for k in detectors},
        "all_seven_passes": sum(r["all_seven_passed"] == "True" for r in checked),
        "weighted_strict_bypass_pct": float(mean("weighted_strict_bypass_pct")),
        "quality_metrics": {k: float(mean(k)) for k in metrics},
        "quality_score": float(mean("quality_score")), "base_overall_score": float(base_mean),
        "finalist_cutoff": float(cutoff), "needs_blind_preference_review": base_mean >= cutoff,
    }
    if report is not None:
        _write_report(report, checked, detectors, metrics)
    return result


def score_evidence(manifest: dict, scores: list[dict], *, report: TextIO | None = None) -> dict:
    """Validate all contributor observations and calculate December scores offline."""
    rules, sources, _, allowed, _ = _reference()
    pairs = manifest.get("pairs")
    if (not isinstance(scores, list) or not isinstance(pairs, list)
            or len(pairs) != len(sources) or len(scores) != len(sources)):
        raise ValueError("Expected exactly 50 pairs and 50 evidence rows")
    fields = set(evidence_columns())
    checked = []
    for (sample, source), pair, row in zip(sources.items(), pairs, scores, strict=True):
        if (not isinstance(row, dict) or row.keys() != fields
                or any(type(value) is not str for value in row.values())):
            raise ValueError(f"{sample}: expected the exact evidence fields as text")
        if (not isinstance(pair, dict) or pair.get("sample_id") != sample or row["sample_id"] != sample
                or row["source_sha256"] != source["sha256"] or row["source_sha256"] != pair.get("source_sha256")
                or row["output_sha256"] != pair.get("output_sha256")
                or not re.fullmatch(r"[a-f0-9]{64}", row["output_sha256"])):
            raise ValueError(f"{sample}: incorrect evidence order, ID or text commitment")
        sections = row["copyleaks_all_sections_human"]
        if sections not in ("True", "False") or (row["copyleaks_verdict"] == "human" and sections != "True"):
            raise ValueError(f"{sample}: inconsistent Copyleaks section evidence")
        medians = {}
        for key in rules["quality_weights_percent"]:
            grades = [_grade(key, row[f"judge_{i}_{key}"], f"{sample}, judge {i}")
                      for i in range(1, len(rules["quality_models"]) + 1)]
            medians[key] = str(median(grades))
        normalized = {**row, **medians}
        checked.append({**normalized, **_derive(normalized, rules, allowed)})
    return _summarize(manifest, checked, report)


def review_scores(manifest: dict, path: Path, *, report: TextIO | None = None) -> dict:
    """Check a historical December scores.csv export containing normalized medians."""
    rules, sources, fields, allowed, _ = _reference()
    pairs = {p["sample_id"]: p for p in manifest["pairs"]}
    if len(manifest["pairs"]) != len(sources) or pairs.keys() != sources.keys():
        raise ValueError("Expected exactly the 50 frozen sample IDs")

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
                for key in rules["quality_weights_percent"]:
                    _grade(key, row[key], sample)
                computed = _derive(row, rules, allowed)
                for key in rules["detector_weights_percent"]:
                    flag = key + "_strict_human"
                    if row[flag] != computed[flag]:
                        raise ValueError(f"{sample}: strict verdict mismatch for {key}")
                for key in ("weighted_strict_bypass_pct", "quality_score", "base_overall_score"):
                    if _points(row, key) != Decimal(computed[key]):
                        raise ValueError(f"{sample}: {key} does not match the December rules")
                checked.append({**computed, **row})
    except csv.Error as error:
        raise ValueError("Malformed CSV") from error
    if pairs:
        raise ValueError("Missing scored samples")
    return _summarize(manifest, checked, report)
