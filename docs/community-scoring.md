# Score your 50 rewrites for a community submission

Scan each of the 50 rewrites with seven detectors. Have three judges independently evaluate all eight writing metrics for each source and rewrite pair. HumanizerEval checks all 50 records and selects five at random for independent checks after submission. A maintainer must approve the result.

Use your provider accounts with the [December detector and scoring rules](../reports/2026-12-19-ecogpt-comparison/) and the [public community judging prompt](community-judge.txt). The original production prompt remains private. Community results are contributor measurements subject to sample verification. A spot check cannot certify every provider response.

## 1. Prepare the scoring sheet

Start with the [submission guide](../CONTRIBUTING.md). Finish and save all 50 first successful rewrites before looking at scores. From the repository root, run the following command with your completed CSV.

```sh
python3 scripts/submissions.py score-template completed.csv
```

Use the path to your local copy in place of `completed.csv` throughout this guide. Keep it outside Git. The command creates `private/scores.csv` with the sample IDs and hashes of the exact inputs and outputs. Keep those fields, the header and row order intact. Use a UTF-8 CSV editor that preserves text values like model names and quotes feedback containing commas. Keep the original provider reports, dates, resolved versions, settings and retry history privately for review. Never commit credentials, texts, response logs or this score sheet.

**Check model access and account limits.** A complete run uses 350 detector scans and 150 quality evaluations. Retries may use additional credits under your provider plans. Confirm access to every model and setting below. If a version has changed, a provider returns unfamiliar labels or the score scale is unclear, pause and ask the maintainers. Do not substitute a newer model or relabel an unexpected result. Use the first complete result. Retry only a missing or invalid response with the same text and settings. Record the reason. A timeout or refusal cannot be entered as zero.

## 2. Scan each rewrite with all seven detectors

Send the exact full `output_text` alone, including its original formatting. For each detector prefix below, fill `<prefix>_returned_model`, `<prefix>_human_score` and `<prefix>_verdict`. The returned model column uses the exact identifiers below. Check them against your provider reports. ZeroGPT uses the published placeholder `vendor-managed`.

Enter the document human score as a number from 0 to 100 without a percent sign. Keep the reported precision. Multiply a human fraction by 100. If the provider reports only a complementary AI percentage, subtract it from 100. For example, 23.4% AI gives 76.6 human on that scale. In a multiclass report, use the human class directly. Never add the mixed class to human. Preserve the verdict independently of the score.

| Detector, prefix and weight | Settings and returned model | Accepted verdicts and strict pass |
| --- | --- | --- |
| [Pangram](https://www.pangram.com/) · `pangram` · 30% | Text 4.1 · `4.1` | `Human` passes. `AI` and `Mixed` fail. |
| [GPTZero](https://gptzero.me/) · `gptzero` · 25% | 5.0b English · `2026-11-04-base` | `human` passes. `ai` and `mixed` fail. |
| [Originality.ai](https://originality.ai/) · `originality` · 20% | Standard 5.0, AI scan only, scan storage off · `model-5.0` | `human` passes. `ai` and `mixed` fail. |
| [Copyleaks](https://copyleaks.com/) · `copyleaks` · 15% | English, Extra Sensitive level 3, live mode, explanations off · `v11.0` | `human` requires the checks below. `ai` and `mixed` fail. |
| [Winston AI](https://gowinston.ai/) · `winston` · 5% | English, sentence details on · `5.3` | Leave the verdict empty. Human Score ≥80 passes regardless of the paraphrase flag. |
| [ZeroGPT](https://www.zerogpt.com/) · `zerogpt` · 4% | `vendor-managed` | Copy the complete feedback exactly. See the six labels below. |
| [WasItAIGenerated](https://www.wasitaigenerated.com/) · `wasitaigenerated` · 1% | `tropa-3` in `depth` mode · `tropa-3` | `human` passes. `ai`, `likely_ai` and `uncertain` fail. Send the full rewrite even though the document score covers its opening 512 tokens. |

**Copyleaks.** Use the human summary fraction × 100. Inspect every valid section. Enter `True` in `copyleaks_all_sections_human` only when all are human, otherwise enter `False`. A strict pass requires a human summary of 1, an AI summary of 0 and every valid section human. A wholly AI result is `ai`. A combination of human and AI sections is `mixed`. Resolve missing or conflicting evidence before submitting.

**ZeroGPT.** These are the exact feedback strings in the [published December scores](../reports/2026-12-19-ecogpt-comparison/data/scores.csv). The qualifier after a comma changes the outcome.

| Feedback | Pass |
| --- | --- |
| `Your Text is Human Written` | Yes |
| `Your Text is Most Likely Human written` | Yes |
| `Your Text is Most Likely Human written, may include parts generated by AI/GPT` | No |
| `Your Text contains mixed signals, with some parts generated by AI/GPT` | No |
| `Your Text is AI/GPT Generated` | No |
| `Most of Your Text is AI/GPT Generated` | No |

## 3. Grade every source and rewrite with three independent judges

After creating the score sheet, you can preview the quality run with the optional OpenRouter helper. The command below is a dry run. See the [submission guide](../CONTRIBUTING.md) for instructions on running the judges in batches.

```sh
python3 scripts/community_judges.py completed.csv
```

If running the judges directly, start a fresh evaluation per pair and model. Use the [community prompt](community-judge.txt) as the system message. Send the user message as one JSON object with two strings, `input_text` for the exact original and `output_text` for the saved rewrite. Use a JSON encoder to preserve punctuation and line breaks. Use the native provider for each model and disable fallbacks. Withhold product names, detector results, prior grades and rankings. If a report cuts off, keep the same model, reasoning, rubric and texts and increase the response allowance. Retain the first complete report from each judge.

| Column prefix | Dated model ID | Reasoning |
| --- | --- | --- |
| `judge_1_` | `openai/gpt-6.2-sol-20261117` | High |
| `judge_2_` | `anthropic/claude-opus-5.5-20260921` | High |
| `judge_3_` | `google/gemini-4-carbon-20261110` | Medium |

Each judge returns a JSON object with eight integer grades keyed by the column suffixes below. Enter all **24 individual normalized grades** per row. For example, `judge_2_meaning` holds Claude’s meaning grade. The five-point scale uses `20` for a severe failure, `40` for major problems, `60` for a mixed result, `80` for minor problems and `100` for an excellent result. Each binary check earns `100` if clean and `0` otherwise. Enter already normalized grades directly.

| Column suffix | Weight | Grading rule |
| --- | ---: | --- |
| `readability` | 25% | Rate clarity, fluency and natural phrasing. |
| `meaning` | 20% | Rate how well the rewrite preserves the main message, argument and key points. |
| `structure` | 15% | Rate organization, logical flow and coherence. |
| `factual_consistency` | 10% | Clean only with zero critical changes to source facts. Check names, quantities and attribution. |
| `completeness` | 10% | Rate retention of substantive information and supporting details. |
| `grammar_syntax` | 10% | Divide introduced errors by the whitespace-separated rewrite word count, multiply by 100 and round to two decimals. Clean at 0.50 or less. |
| `hallucination_free` | 5% | Clean only with zero flagged unsupported additions. |
| `stance_preservation` | 5% | Rate preservation of position, certainty, scope, attribution and intent. |

## 4. Calculate your results and submit

Run the [pack command](../CONTRIBUTING.md) with your completed rewrite file, `--scores private/scores.csv` and your run details. The tool calculates these values for each row.

- **Weighted strict bypass** adds the weights of passing detectors. Passing only Pangram and GPTZero earns 55 points.
- **Writing quality** takes the middle of the three normalized grades for each metric, then adds the weighted grades. For example, meaning grades of 60, 100 and 80 give a median of 80 and contribute 16 points.
- **Base score** combines 70% weighted bypass and 30% quality. A rewrite with 55 bypass and 80 quality earns 62.50. Every rewrite contributes equally to the 50-row averages.

Review the local `results.csv`. The [EcoGPT example](https://www.humanizereval.com/data/2026-12/submission-example-results.csv) shows the result format. The submission sheet requires the individual judge grades, which the example omits. The separate finalist preference bonus belongs to the maintainer review process.

Open a pull request with only the generated public manifest. Use the [verified upload form](https://www.humanizereval.com/submit/) for the private JSON containing the texts and scores. Confirm permission in both the PR and the form for readers to download all 50 full input and output pairs from your tool’s profile after approval and release. A maintainer checks the hashes and calculations, draws the random sample and reruns the checks. Discrepancies can trigger further review before approval.
