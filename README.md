# StealthGPT Humanizer Benchmark

This repository publishes dated benchmarks of [StealthGPT](https://stealthgpt.ai/) outputs. AI-detection performance and writing quality are measured separately.

## November 2026 edition and follow-ups

The latest report compares 18 humanizers on 50 identical frozen inputs, including Ink Strong's December 4 follow-up. It publishes scores, source/output hash commitments, per-humanizer files and a standalone verifier, while withholding humanized text and internal quality logic. The overall score combines weighted detector bypass (70%) with eight-metric automated quality (30%). Earlier November outputs and scores are preserved unchanged. [Ink Strong results and verification](reports/2026-12-04-ink-comparison/).

## Methodology history

The [methodology archive](docs/methodology-archive.md) preserves each published edition's original settings and scoring rules, pinned source commit, and file hashes. Browse the [dated methodology pages](https://www.humanizereval.com/methodology/archive/) or the [machine-readable catalog](methodology-archive/index.json). New reports must be archived and pass the coverage check before publication.

## AI detectors

Every output is evaluated through the APIs of:

- [Pangram](https://www.pangram.com/)
- [GPTZero](https://gptzero.me/)
- [Winston AI](https://gowinston.ai/)
- [Originality.ai](https://originality.ai/)
- [ZeroGPT](https://www.zerogpt.com/)

Each report records the API model setting used, such as `v4`, `latest`, `turbo`, or `model-5.0`. When a provider returns the version behind `latest`, that version is also recorded.

## Detector metrics

| Term | Definition |
|---|---|
| Human score | The detector’s human score on a 0–100% scale: 0% means AI and 100% means human. |
| Mean human score | The average human score across every output in the sample. |
| Median human score | The middle human score after ordering all scores. |
| Strict bypass | The detector’s overall verdict was human. Mixed verdicts do not count. |

Human scores are vendor-specific and are not directly comparable across detectors.

## Quality benchmarks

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

- [December 4, 2026 — Ink Strong follow-up on the November frozen inputs; 18-humanizer comparison](reports/2026-12-04-ink-comparison/)
- [November 26, 2026 — 17-humanizer comparison, GPTHuman added](reports/2026-11-26-humanizer-comparison/)
- [November 18, 2026 — 16-humanizer comparison, Superhumanizer added](reports/2026-11-18-humanizer-comparison/)

- [November 17, 2026 — 15-humanizer comparison](reports/2026-11-17-humanizer-comparison/)

- [October 22, 2026 — Humanizer comparison](reports/2026-10-22-humanizer-comparison/)
- [September 30, 2026 — Humanizer comparison](reports/2026-09-30-humanizer-comparison/)
- [September 8, 2026 — Humanizer comparison](reports/2026-09-08-humanizer-comparison/)
- [September 7, 2026 — StealthGPT Super](reports/2026-09-07-stealthgpt-super/)

## Published data

Each report includes anonymized detector scores, aggregates, model versions, and quality benchmark results. Starting with the October 22, 2026 report, the synthetic source texts are also published, along with the prompt and model that produced each one, so anyone can rerun the inputs independently.

Humanized output text, internal IDs, raw API responses, and internal quality-test logic are withheld. Output text and score pairs are excluded to prevent adversarial reuse.
