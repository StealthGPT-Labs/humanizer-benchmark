# Ink Strong: December 4, 2026 follow-up

Ink Strong was evaluated on the same 50 frozen inputs as the November 2026 benchmark. Its 50 outputs are appended to the 850-output November 26 release. Earlier humanizer outputs and scores were not rerun.

## Collection and coverage

| Field | Value |
|---|---|
| Ink collection date | December 4, 2026 (America/Los_Angeles) |
| Humanizer settings | Rewrite mode; shared profile; Strong strength; General context; Auto formality |
| Model identifier | Provider-managed; public version not exposed |
| Inputs | The original 50 frozen synthetic English texts; 34,763 words |
| Outputs | 50; 23,219 words; mean 464.38 words |
| Delivered statuses | 38 completed; 6 completed with warnings; 6 needs review; all retained |
| Added evaluations | 250 detector results; eight quality dimensions on all 50 outputs |
| Combined release | 18 services; 900 outputs; 4,500 detector results |

Ink was used in Rewrite / Strong mode, the recommended rewriting strength for detection-focused use. Each frozen input has one delivered output. No manual output edits or selective reruns were used.

## Ink Strong vs. StealthGPT Super

| Metric | Ink Strong | StealthGPT Super |
|---|---:|---:|
| Overall score /100 | 28.56 | 70.34 |
| Weighted strict bypass | 12.10% | 69.00% |
| Quality score /100 | 66.96 | 73.48 |

StealthGPT Super results are retained from the November run. Ink was added on December 4. The comparison uses identical inputs, detector version labels and scoring rules.

## Detector models, strict bypass and weights

| Detector | Model/version | Weight | Ink Strong | StealthGPT Super |
|---|---|---:|---:|---:|
| Pangram | 4.1 | 40% | 16% (8/50) | 88% (44/50) |
| GPTZero | 5.0b / 2026-11-04-base | 30% | 6% (3/50) | 60% (30/50) |
| Originality.ai | 5.0 / model-5.0 | 20% | 4% (2/50) | 38% (19/50) |
| Winston AI | 5.2 | 5% | 60% (30/50) | 96% (48/50) |
| ZeroGPT | Vendor-managed default | 5% | 2% (1/50) | 68% (34/50) |

Strict bypass requires the detector’s qualifying native human label. Winston uses the benchmark cutoff of Human Score ≥80. Mixed, uncertain and AI outcomes fail. Originality.ai used only model-5.0, with no Max or Turbo scans.

## Quality scores

| Metric | Weight | Ink Strong | StealthGPT Super |
|---|---:|---:|---:|
| Readability and naturalness | 25% | 60.00 | 68.80 |
| Meaning preservation | 20% | 58.40 | 67.20 |
| Structure and coherence | 15% | 51.60 | 62.00 |
| Factual consistency | 10% | 76.00 | 78.00 |
| Completeness | 10% | 85.60 | 94.00 |
| Grammar and syntax | 10% | 100.00 | 100.00 |
| Hallucinations | 5% | 36.00 | 32.00 |
| Stance preservation | 5% | 91.60 | 94.80 |

Higher scores are better throughout; the hallucinations score measures avoidance of unsupported additions. Quality is the weighted sum of these eight dimensions, not a pass rate. Public files retain the legacy CSV field name `provisional_quality_score` for schema compatibility. Private evaluation instructions and implementation are not published.

## Combined leaderboard

| Rank | Humanizer | Overall /100 | Weighted bypass | Quality /100 | Length ratio |
|---:|---|---:|---:|---:|---:|
| 1 | Phrasly Ultra | 87.60 | 94.80% | 70.80 | 0.93 |
| 2 | StealthGPT Super | 70.34 | 69.00% | 73.48 | 1.08 |
| 3 | WriteHuman | 56.21 | 60.00% | 47.38 | 1.04 |
| 4 | GPTHuman | 42.09 | 26.90% | 77.52 | 1.23 |
| 5 | Rephrasy | 37.49 | 27.60% | 60.56 | 1.11 |
| 6 | Undetectable.ai | 32.72 | 23.70% | 53.76 | 1.22 |
| 7 | Clever Humanizer | 31.80 | 14.60% | 71.94 | 1.00 |
| 8 | ZeroGPT Humanizer | 30.76 | 20.40% | 54.94 | 1.21 |
| 9 | BypassGPT | 28.71 | 9.40% | 73.78 | 1.42 |
| 10 | Ink Strong | 28.56 | 12.10% | 66.96 | 0.67 |
| 11 | Grubby | 28.36 | 10.40% | 70.28 | 1.19 |
| 12 | Grammarly Pro | 27.60 | 3.70% | 83.38 | 1.23 |
| 13 | Humbot | 27.56 | 9.90% | 68.78 | 1.41 |
| 14 | Solvely | 25.97 | 6.10% | 72.32 | 1.15 |
| 15 | RewriteAI | 22.98 | 5.50% | 63.78 | 1.22 |
| 16 | QuillBot | 22.79 | 1.50% | 72.46 | 1.04 |
| 17 | Superhumanizer | 19.41 | 5.50% | 51.88 | 0.98 |
| 18 | HIX Bypass | 16.62 | 4.60% | 44.66 | 1.15 |

Overall = 70% weighted bypass + 30% quality, computed per output and averaged. Length ratio is the mean output-word/input-word ratio and does not affect the score.

## Public verification

This release publishes scores, source texts, recorded settings and SHA-256 input/output commitments. It withholds humanized outputs, raw responses, credentials and private quality instructions. The standalone verifier recomputes score arithmetic, summary aggregates and coverage and checks the unchanged 850-row baseline byte prefix and all 17 existing provider CSVs.

Run from the repository root:

```sh
python3 scripts/verify_ink_report.py reports/2026-12-04-ink-comparison
```

- [900 score rows](data/scores.csv)
- [50 Ink score rows](data/humanizers/ink.csv)
- [50 frozen source texts, prompts and generation models](data/source-texts.csv)
- [Input/output commitments](data/output-commitments.csv)
- [Summary](data/summary.json)
- [Scoring methodology](data/methodology.json)
- [Provenance commitments](data/provenance.json)
- [File manifest](manifest.json)
