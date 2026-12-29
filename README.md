# StealthGPT Humanizer Benchmark

This repository publishes dated benchmarks of [StealthGPT](https://stealthgpt.ai/) outputs. AI-detection performance and writing quality are measured separately.

## Submit a humanizer

[Run your humanizer through the developer portal](https://www.humanizereval.com/submit/). The portal sends 50 frozen inputs to your API, scans every rewrite with seven detectors and gets three independent quality reports per pair. A maintainer must approve each entry before publication. Approved releases include all 50 input and rewrite pairs on the humanizer’s profile.

[Contributor guide](CONTRIBUTING.md) · [Instructions for AI agents](https://portal.humanizereval.com/agents) · [Markdown for your agent](https://portal.humanizereval.com/agent-setup.md)

## December 2026 edition

The [December 29 website recheck](reports/2026-12-29-detectorproof-web-recheck/) places DetectorProof Ultra **sixth of 25 (74.50)** with 79.00% weighted strict bypass and 64.00 quality. The same 50 inputs went through the website. The other 24 scores and the original preference bonuses remain unchanged.

[Current leaderboard](reports/2026-12-29-detectorproof-web-recheck/data/final-leaderboard.csv) · [All scores](reports/2026-12-29-detectorproof-web-recheck/data/scores.csv) · [Archived rules](https://www.humanizereval.com/methodology/archive/2026-12-29-detectorproof-web-recheck/)

### Earlier December editions

The [December 28 DetectorProof addition](reports/2026-12-28-detectorproof-comparison/) brings the field to 25 humanizers. DetectorProof ranked **second overall (91.42)** with 97.82% weighted strict bypass and 76.50 writing quality. The December 10 finalists retain their original bonuses. Later entries receive their base scores.

[December 28 leaderboard](reports/2026-12-28-detectorproof-comparison/data/final-leaderboard.csv) · [Scores for all 1,250 rewrites](reports/2026-12-28-detectorproof-comparison/data/scores.csv) · [DetectorProof data pack](https://www.humanizereval.com/humanizers/detectorproof/#data-pack) · [Archived rules](https://www.humanizereval.com/methodology/archive/2026-12-28-detectorproof-comparison/)

The [December 19 EcoGPT follow-up](reports/2026-12-19-ecogpt-comparison/) compares 24 humanizers on the same 50 frozen inputs. [EcoGPT Humanizer](https://ecogpt.com/) in Instant mode ranked **fourth overall (77.80)**, fifth on weighted strict bypass (79.00%) and third on writing quality (75.00). Sixteen of its 50 rewrites passed all seven detectors. The [original December 10 edition](reports/2026-12/) preserves the 23 earlier results and 450 blind preference ballots.

[Full leaderboard](reports/2026-12-19-ecogpt-comparison/data/final-leaderboard.csv) · [Scores for all 1,200 rewrites](reports/2026-12-19-ecogpt-comparison/data/scores.csv) · [Scoring rules](https://www.humanizereval.com/methodology/archive/2026-12-19-ecogpt-comparison/)

Run `python3 -m unittest scripts.test_december_reports -v` to check the December editions' file hashes, retained rows and ballot aggregates, then recalculate scores and ranks from the published data.

## November 2026 edition and follow-ups

The final November report compares 18 humanizers on 50 identical frozen inputs, including Ink Strong's December 4 follow-up. It publishes scores, source/output hash commitments, per-humanizer files and a standalone verifier, while withholding humanized text and internal quality logic. The overall score combines weighted detector bypass (70%) with eight-metric automated quality (30%). Earlier November outputs and scores are preserved unchanged. [Ink Strong results and verification](reports/2026-12-04-ink-comparison/).

## Methodology history

The [methodology archive](docs/methodology-archive.md) preserves each published edition's original settings and scoring rules, pinned source commit, and file hashes. Browse the [dated methodology pages](https://www.humanizereval.com/methodology/archive/) or the [machine-readable catalog](methodology-archive/index.json). New reports must be archived and pass the coverage check before publication.

## AI detectors

The December benchmark uses seven detectors. Weights measure how much a strict human verdict contributes to the weighted bypass score.

- [Pangram](https://www.pangram.com/) 4.1 (30%)
- [GPTZero](https://gptzero.me/) 5.0b (25%)
- [Originality.ai](https://originality.ai/) 5.0 (20%)
- [Copyleaks](https://copyleaks.com/) v11.0 (15%)
- [Winston AI](https://gowinston.ai/) 5.3 (5%)
- [ZeroGPT](https://www.zerogpt.com/) vendor-managed (4%)
- [WasItAIGenerated](https://www.wasitaigenerated.com/) tropa-3 (1%)

Each report records the API model setting used for its edition. When a provider returns the version behind `latest`, that version is also recorded.

## Detector metrics

| Term | Definition |
|---|---|
| Human score | The detector’s human score on a 0–100% scale: 0% means AI and 100% means human. |
| Mean human score | The average human score across every output in the sample. |
| Median human score | The middle human score after ordering all scores. |
| Strict bypass | The result meets the edition’s human verdict rule. In December, Winston requires a Human Score of at least 80. Mixed verdicts fail. |

Human scores are vendor-specific and are not directly comparable across detectors.

## Quality benchmarks

For each December rewrite, we take the median of three independent judges’ grades on each of eight dimensions. The [quality rubric](reports/2026-12-19-ecogpt-comparison/#writing-quality) defines each dimension and weight. The base score gives weighted bypass 70% and quality 30%. The top three by base score share a five-point bonus according to blind preference votes.

### Earlier pass/fail editions

| Benchmark | Definition |
|---|---|
| Factual consistency | Key claims, numbers, citations, and named entities remain accurate and correctly attributed. |
| Completeness | Important ideas and data from the source are retained. |
| Naturalness | Wording is fluent and free of awkward or clunky phrasing. |
| Syntax integrity | Sentences are grammatically complete and free of disruptive run-ons or punctuation errors. |
| Stance preservation | The source’s position, tone, and intent are not reversed or distorted. |

For the earlier pass/fail editions, a quality pass means no issue remained in that dimension after automated inspection, correction, and re-inspection. Internal models, prompts, scoring logic, and thresholds are not disclosed.

## Benchmark rules

- Every detector receives the same output.
- Detector models and resolved versions are recorded for each run.
- Detector and quality results are reported separately.
- Each report states its sample size, language, selection method, Humanizer model, and date.

## Reports

- [December 19, 2026 — 24-humanizer comparison with EcoGPT Instant](reports/2026-12-19-ecogpt-comparison/)
- [December 10, 2026 — 23-humanizer comparison with seven detectors and blind preference](reports/2026-12/)

- [December 4, 2026 — Ink Strong follow-up on the November frozen inputs; 18-humanizer comparison](reports/2026-12-04-ink-comparison/)
- [November 26, 2026 — 17-humanizer comparison, GPTHuman added](reports/2026-11-26-humanizer-comparison/)
- [November 18, 2026 — 16-humanizer comparison, Superhumanizer added](reports/2026-11-18-humanizer-comparison/)

- [November 17, 2026 — 15-humanizer comparison](reports/2026-11-17-humanizer-comparison/)

- [October 22, 2026 — Humanizer comparison](reports/2026-10-22-humanizer-comparison/)
- [September 30, 2026 — Humanizer comparison](reports/2026-09-30-humanizer-comparison/)
- [September 8, 2026 — Humanizer comparison](reports/2026-09-08-humanizer-comparison/)
- [September 7, 2026 — StealthGPT Super](reports/2026-09-07-stealthgpt-super/)

## Published data

Each report includes anonymized detector scores, aggregates, model versions, and quality benchmark results. October and November reports include synthetic source texts. The December score files identify each frozen input and rewrite by SHA-256 commitment, along with the source model, genre and topic in the source catalog.

This repository excludes rewrite text, private review evidence, internal IDs, raw API responses and internal quality-test logic. When an approved community entry goes live, readers can download its 50 complete frozen inputs and matching rewrites from that humanizer’s individual page on [HumanizerEval](https://www.humanizereval.com/).
