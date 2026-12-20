# December 2026 humanizer benchmark with EcoGPT

On December 19, 2026, we tested [EcoGPT Humanizer](https://ecogpt.com/) on the same 50 frozen inputs as the [December 10 benchmark](https://www.humanizereval.com/methodology/archive/2026-12/). The expanded leaderboard covers 24 humanizers, 1,200 rewrites, 8,400 detector results, 3,600 writing quality reports and 450 blind preference ballots.

## EcoGPT results

EcoGPT ranked fourth overall at 77.80 out of 100, fifth for weighted strict bypass at 79.00% and third for writing quality at 75.00. Sixteen of its 50 rewrites passed all seven detectors. The three highest base scores still belonged to Phrasly Ultra, WriteHuman and StealthGPT Super. We retained their 450 original preference ballots and all 23 prior humanizers' scores. Rank changes reflect the addition of EcoGPT.

We used Instant mode on the EcoGPT website. The site did not identify the underlying model version. We submitted 44 passages as plain text, five as unmodified text files and one through the site's starter question. The first pass produced 42 rewrites and recovery supplied eight more. EcoGPT later marked sample 041 as stopped. We scored the saved 806-word export unchanged. A retry of the same text on Originality.ai 5.0 returned a verdict for sample 040. Four incomplete Gemini reports were recovered under the December quality rules.

## EcoGPT by detector

| Detector | Weight | Strict passes | Pass rate |
| --- | ---: | ---: | ---: |
| Pangram 4.1 | 30% | 43 of 50 | 86% |
| GPTZero 5.0b | 25% | 42 of 50 | 84% |
| Originality.ai 5.0 | 20% | 22 of 50 | 44% |
| Copyleaks v11.0 | 15% | 50 of 50 | 100% |
| Winston AI 5.3 | 5% | 49 of 50 | 98% |
| ZeroGPT | 4% | 34 of 50 | 68% |
| WasItAIGenerated tropa-3 | 1% | 39 of 50 | 78% |

[View the expanded leaderboard](data/final-leaderboard.csv) · [View the December 19 methodology archive](https://www.humanizereval.com/methodology/archive/2026-12-19-ecogpt-comparison/) · [View the original December report](../2026-12/)

## Frozen inputs and coverage

The corpus crosses five source models with ten genres, one text per model and genre. The models were GPT-6.1 Sol, Claude Sonnet 5.5, Gemini 4 Argon, Grok 4.7, and DeepSeek V4.1 Flash. Each contributed ten inputs. A seeded selection drew five topics per genre from a 100-topic bank across five categories. The inputs average 518.3 words, with a minimum of 455 and a maximum of 588.

The active corpus preserves 49 original first responses and one authorized regeneration of sample 034 following a cut-off response. Each humanizer received exactly the same text for each sample. The scored rewrite corpus contains 735,925 words, including 26,937 from EcoGPT. In the December 10 edition, WalterWrites joined as a 50-output addition using the same inputs and scoring rules. The prior 1,100 scored outputs were retained.

## Detector scoring

| Detector and settings | Weight | Strict human pass |
| --- | ---: | --- |
| Pangram 4.1 | 30% | Native Human verdict |
| GPTZero 5.0b English (`2026-11-04-base`) | 25% | Native human classification |
| Originality.ai standard 5.0 (`model-5.0`), AI scan only, scan storage off | 20% | Native human prediction |
| Copyleaks vendor-managed v11.0, English, Extra Sensitive level 3, live mode, explanations off | 15% | Human summary, zero AI summary, and every valid section classified human |
| Winston AI 5.3, English, sentence details enabled | 5% | Human Score of at least 80. The paraphrase flag is a separate diagnostic. |
| ZeroGPT, vendor-managed | 4% | Exact Human Written or Most Likely Human written feedback, without an additional AI qualification |
| WasItAIGenerated `tropa-3`, `depth` | 1% | Native human verdict. The full rewrite was submitted and the document score covers the opening 512 tokens. |

Each strict pass earns the detector's weight in points. The weighted bypass score is the arithmetic mean of the 50 per-rewrite weighted totals. A mixed or uncertain verdict fails under this mapping. Pending or invalid requests were resolved before scoring, and the full seven-detector denominator applies to every rewrite. These weights define this benchmark's scoring policy.

## Writing quality

Three models independently compared each original with its saved rewrite. The panel used dated model selectors and the native provider routes with fallbacks disabled.

| Judge | Model | Reasoning |
| --- | --- | --- |
| GPT-6.2 Sol | `openai/gpt-6.2-sol-20261117` | High |
| Claude Opus 5.5 | `anthropic/claude-opus-5.5-20260921` | High |
| Gemini 4 Carbon | `google/gemini-4-carbon-20261110` | Medium |

| Metric | Weight | What the metric measures |
| --- | ---: | --- |
| Readability | 25% | Natural phrasing, fluent writing, and clarity |
| Meaning | 20% | Preservation of the message, argument, and key points |
| Structure | 15% | Organization, coherence, and logical progression |
| Factual consistency | 10% | A clean check requires zero critical changes to source facts |
| Completeness | 10% | Retention of substantive information and supporting details |
| Grammar and syntax | 10% | A clean check permits at most 0.50 introduced errors per 100 rewrite words, after rounding error density to two decimal places |
| Hallucinations | 5% | A clean check requires zero flagged unsupported additions. A higher score indicates fewer unsupported additions. |
| Stance | 5% | Preservation of position, certainty, scope, attribution, and intent |

Five metrics use an ordinal 1–5 rating converted to 20–100. Facts, grammar, and hallucinations use 100 for a clean check or 0 otherwise. For each rewrite, the benchmark takes the median of the three normalized judge scores for each metric, then applies the metric weights. Each humanizer's quality score is the mean of these 50 results. Incomplete quality reports were recovered using the same judge, reasoning setting, rubric, source, and rewrite with a larger response allowance.

## Overall score and blind preference

The base score is 70% weighted bypass plus 30% writing quality. The three highest base scores qualified for blind preference. An exact tie at the finalist cutoff uses unrounded writing quality, then unrounded weighted bypass, then the committed seeded draw.

The same three judges chose the rewrite they expected a typical user to prefer for the source's purpose. Each independent ballot included the original and three anonymously labeled rewrites. Service identities, ranks, detector results, quality scores, and previous ballots were withheld. The three orders use a seeded starting position and orientation, with each rewrite appearing in each position once per judge and source.

A single choice earns one vote credit. A tie shares that credit equally. The first pass included 48 Gemini ballots with no choice. A revised pass reran just those ballots at the same text and order, requiring a choice. The final panel kept the other 402 ballots, including one Claude tie.

The final score equals the base score plus five times the finalist's share of vote credits, capped at 100. Shares use 450 ballots. Humanizers outside the finalist stage receive zero bonus. Final ranks use unrounded scores and exact ties share a rank. The 450 ballots are repeated judgments of 50 sources.

The final panel picked the same set in all three orders for 113 of 150 judge–source groups (75.33%). It agreed in 375 of 450 round pairs (83.33%). Across all judges and orders, the selection agreed on 23 of 50 sources.

## Verification files

- [Per-rewrite scores](data/scores.csv) joins detector verdicts, strict passes, quality metric medians, word counts, and text commitments.
- [Source commitments](data/source-commitments.csv) records corpus metadata and SHA-256 of each canonical source text.
- [Output commitments](data/output-commitments.csv) records each source–rewrite pair and its text hashes.
- [Final leaderboard](data/final-leaderboard.csv) and [exact score components](data/final-leaderboard-exact.json) preserve display and ranking precision.
- [Preference by judge](data/finalist-preference-by-judge.csv) and [judge consistency](data/judge-consistency.csv) contain aggregate ballot evidence.
- [Release manifest](data/release-manifest.json) lists export hashes and the methodology revision commitments.

Text commitments identify exact UTF-8 inputs and rewrites without disclosing their contents. Each sample carries equal weight in scoring regardless of word count.
