# Submit a humanizer to HumanizerEval

Run your humanizer on the 50 frozen December inputs and submit your rewrites with their detector results and writing quality scores. We verify all 50 records and independently rerun the checks on five randomly selected pairs. Every submission needs maintainer approval.

**Before you start**, confirm you can authorize public downloads of all 50 complete inputs and matching rewrites from your tool’s profile.

Read the [detector settings, model versions and grading instructions](docs/community-scoring.md). The community process uses the [December scoring weights](https://www.humanizereval.com/methodology/archive/2026-12-19-ecogpt-comparison/) with a separate [public judging prompt](docs/community-judge.txt). If a version or setting is unavailable, ask us before proceeding. You can also [suggest a humanizer](https://www.humanizereval.com/suggest-humanizer/) without running the benchmark.

## 1. Save 50 rewrites

1. Fork this repository, clone your fork and create a branch from the latest `main`. Run the commands below from the repository root using Python 3.10 or later. The tools use the standard library.
2. Download the [template with 50 frozen inputs](https://www.humanizereval.com/data/2026-12/submission-template.csv) and save it as `completed.csv` in your Downloads folder. Substitute the path to your file in each command if you save it elsewhere.
3. Run every original with the same publicly available model and settings. Save the first successful rewrite in `output_text` without edits. Keep every `sample_id`, character of `input_text` and row in its original order. Use UTF-8 CSV with quoted multiline fields. The [source list](reports/2026-12-19-ecogpt-comparison/data/source-commitments.csv) identifies each original by model, genre, topic and SHA-256 hash.
4. Record model, mode, date, retries and refusals. Ask for review if any rewrite is missing. Never substitute an input, select a favorite attempt or tune against detector feedback.

Keep all texts, scores and credentials out of your fork, commit history, PR comments and attachments. Anyone can read public files before automated checks run.

## 2. Score the rewrites

Check that your provider accounts support the required settings and have enough capacity for **350 detector scans and 150 quality evaluations**. Normal provider usage limits and credit rates apply.

Create the score sheet. This checks your text pairs and fills the sample IDs and hashes in `private/scores.csv`.

```sh
python3 scripts/submissions.py score-template ~/Downloads/completed.csv
```

Follow the [scoring guide](docs/community-scoring.md) for the exact settings, required values and examples. For each rewrite, run the seven detectors and enter the model, human score and verdict fields plus the Copyleaks section check. Then collect all eight grades independently from each of three judges. You can enter the grades manually or use the optional helper below. Preserve the first complete provider results and retain the original receipts privately for audit.

### Optional OpenRouter helper for the three judges

Close the spreadsheet before running the helper. Preview the number of missing quality evaluations without sending anything.

```sh
python3 scripts/community_judges.py ~/Downloads/completed.csv
```

To run the judges, configure `OPENROUTER_API_KEY` in your local environment. The next commands send each source and rewrite to the judges through your OpenRouter account. Start with three evaluations and check the results and account usage before continuing.

```sh
python3 scripts/community_judges.py ~/Downloads/completed.csv --run --limit 3
```

```sh
python3 scripts/community_judges.py ~/Downloads/completed.csv --run --limit 147
```

The limit counts requests for this invocation. The helper saves each complete evaluation to `private/scores.csv`, skips completed grades and stops on errors. Check the provider history before retrying an interrupted request. The helper never runs the seven detector scans. Keep your key local.

## 3. Calculate scores and prepare the submission

Use your own public homepage, model, settings, run date and a unique lowercase slug. Use the company domain you will verify on the upload page.

```sh
python3 scripts/submissions.py pack ~/Downloads/completed.csv \
  --scores private/scores.csv \
  --slug example-writer-v2 --name "Example Writer" \
  --website https://example.com --model "Version 2" \
  --settings "Balanced, English, default options" --run-date 2026-12-19
```

The packer checks the 50 pairs and score rows, then computes strict bypass, median grades, weighted quality and the 70/30 base score. It prints the averages and creates three files. It will never overwrite a previous run. For a correction, keep the old files outside the checkout and generate a matching new set.

| File | Where it goes |
| --- | --- |
| `private/example-writer-v2/results.csv` | Your local 50-row report. [View an EcoGPT example](https://www.humanizereval.com/data/2026-12/submission-example-results.csv). This file excludes the individual judge grades and finalist bonus. |
| `submissions/2026-12/example-writer-v2.json` | The only file for your public PR. It records public settings, counts and hashes linking the texts, score sheet and rubric. |
| `private/example-writer-v2.json` | The private upload with 50 text pairs and all score observations. Keep it unchanged and at most 1 MiB. |

## 4. Open a pull request and upload your evidence

```sh
python3 scripts/submissions.py check submissions/2026-12/example-writer-v2.json
git add -- submissions/2026-12/example-writer-v2.json
git diff --cached --stat
git commit -m "Submit Example Writer v2 for December review"
git push -u origin HEAD
```

Check your entire branch history. Open a pull request from your fork to `StealthGPT-Labs/humanizer-benchmark:main`. Include your tool, version, settings, dates, retries, exceptions and reproduction steps. Confirm in the PR that you have permission to share the texts for evaluation and authorize HumanizerEval to publish the scores, hashes and all 50 full input and output pairs.

Go to [Submit a community benchmark](https://www.humanizereval.com/submit/), enter the PR number, select your private JSON and confirm permission to publish the pairs. Verify your work email and submit the file. If the data changes, regenerate the files, update your PR and submit the matching upload again.

## 5. Review and publication

The public check validates the commitments. A maintainer matches your private upload, recalculates every score offline and independently reruns the seven detectors and three judges on five randomly chosen pairs. We may request additional evidence or expand the audit if results differ. See the [maintainer checklist](docs/submission-review.md).

Changes after approval require fresh review. A merge records acceptance. When we publish your entry in a dated release, your humanizer’s individual page will offer a download of all 50 complete frozen inputs and matching rewrites. The original upload, individual judge reports and contact details stay private.

The release identifies community results as contributor-scored with sample verification and preserves previous reports. The maintainer handles any required finalist preference stage separately.
