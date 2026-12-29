# December 2026 humanizer benchmark with DetectorProof

[DetectorProof](https://detectorproof.com) ranks second overall at **91.42** and first on base score at **91.424**. Phrasly Ultra retains first place at 94.67. DetectorProof recorded 97.82% weighted strict bypass and 76.50 for writing quality. **36 of its 50 rewrites passed all seven detectors.**

[Leaderboard](data/final-leaderboard.csv) · [All 1,250 score rows](data/scores.csv) · [Download DetectorProof’s 50 pairs](https://www.humanizereval.com/humanizers/detectorproof/#data-pack) · [Archived methodology](https://www.humanizereval.com/methodology/archive/2026-12-28-detectorproof-comparison/)

## What changed on December 28

The developer portal locked 50 rewrites from DetectorProof (dp-v1.14-ultra-max, English, Ultra Max) using the frozen December inputs. The run began December 25 and finished December 28. We recovered missing checks against the same locked outputs. We verified all 350 detector results, 150 quality reports and 50 text pairs before adding the scores. The portal did not record the optional Winston paraphrase flag. That field is empty for DetectorProof and has no effect on scoring.

The original December preference round closed before DetectorProof joined. We retained all 450 published ballots for Phrasly Ultra, WriteHuman and StealthGPT Super. DetectorProof receives its base score with no preference bonus. Its blank preference share means it was ineligible for that round. The 24 previous scores are unchanged. Ranks reflect the larger field.

## DetectorProof by detector

| Detector | Weight | Strict passes | Rate |
|---|---:|---:|---:|
| Pangram 4.1 | 30% | 50/50 | 100% |
| GPTZero 5.0b | 25% | 50/50 | 100% |
| Originality.ai 5.0 | 20% | 46/50 | 92% |
| Copyleaks v11.0 | 15% | 50/50 | 100% |
| Winston AI 5.3 | 5% | 50/50 | 100% |
| ZeroGPT | 4% | 46/50 | 92% |
| WasItAIGenerated tropa-3 | 1% | 37/50 | 74% |

## Scoring and verification

Each humanizer received the same 50 inputs. The base score combines 70% weighted strict bypass and 30% writing quality. The quality score uses the median of three judges for each of eight metrics, then applies the metric weights. The original three finalists share five points in proportion to their blind preference votes. Calculations use full precision.

The combined release covers 25 humanizers, 1,250 rewrites, 765,582 output words, 8,750 scans and 3,750 quality reports. The [scoring rules](data/methodology.json), [output commitments](data/output-commitments.csv) and [release manifest](data/release-manifest.json) support verification. The [December 19 edition](../2026-12-19-ecogpt-comparison/) and [December 10 edition](../2026-12/) remain available.
