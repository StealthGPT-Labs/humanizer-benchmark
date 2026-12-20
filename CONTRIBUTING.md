# Submit a humanizer to HumanizerEval

We accept pull requests for the [December 2026 benchmark](https://www.humanizereval.com/methodology/archive/2026-12-19-ecogpt-comparison/). Submit 50 rewrites for independent testing. We check the original texts, reproduce results and review each entry before it can join the leaderboard.

**Keep your rewrites private.** Anyone can read files in a public fork or pull request, even before the automated checks run. Keep raw inputs, outputs, prompts, credentials, logs and private download links out of GitHub, including comments and past commits.

## 1. Run your humanizer

1. Fork this repository, clone the fork and create a branch from the latest `main`. Use Python 3.10 or later. The submission tool runs offline with the standard library.
2. Download the [50 frozen inputs as a CSV](https://www.humanizereval.com/data/2026-12/submission-template.csv). Save it outside your repository. The [source list](reports/2026-12-19-ecogpt-comparison/data/source-commitments.csv) identifies each text by model, genre, topic and SHA-256 hash.
3. Run each original once with the same publicly available model and settings. Save the first successful rewrite in `output_text` without edits. Preserve all 50 rows in order, the original `sample_id` and every character of `input_text`. Keep the file in UTF-8 CSV format. Fields containing commas, quotation marks or line breaks must remain quoted.
4. Record the model, mode, date, retries and any refusals. Disclose interruptions or changed delivery methods in your PR. Stop and ask for review if any rewrite is missing. Do not replace an input, select a favorite attempt, or tune against detector feedback.

## 2. Package the run locally

From your clone, adapt the example to your actual run. Use the homepage of the company that will verify its email. Use a unique lowercase slug for each new version. Only public settings belong in these flags.

```sh
python3 scripts/submissions.py pack ~/Downloads/submission-template.csv \
  --slug example-writer-v2 --name "Example Writer" \
  --website https://example.com --model "Version 2" \
  --settings "Balanced, English, default options" --run-date 2026-12-19
```

The tool checks the 50 originals and prepares two matching files. It preserves whitespace. If an input fails verification, check whether your editor changed punctuation or line endings. Use the original template to restore the exact input.

| File | Where it goes |
| --- | --- |
| `submissions/2026-12/example-writer-v2.json` | The only file in the public PR. Contains product settings, input and output hashes, output word counts and the private file hash. |
| `private/example-writer-v2.json` | The [private upload form](https://www.humanizereval.com/submit/). Contains the exact input and output pairs. Keep this file unchanged and under 1 MiB. |

## 3. Open a pull request and send the private file

```sh
python3 scripts/submissions.py check submissions/2026-12/example-writer-v2.json
git add -- submissions/2026-12/example-writer-v2.json
git diff --cached --stat
git commit -m "Submit Example Writer v2 for December review"
git push -u origin HEAD
```

Open a pull request from your fork to `StealthGPT-Labs/humanizer-benchmark:main`. Check the entire branch history first. Include the tool name, version and settings, any retries or exceptions, and how a reviewer can reproduce the run. Confirm that you can share the texts for evaluation and allow us to publish scores and verification hashes.

Go to [Submit your humanizer](https://www.humanizereval.com/submit/). Enter the PR number, verify your company email and upload the private JSON. If you change the outputs, regenerate both files, update the PR and send the matching private file again. Never paste the texts into GitHub.

## 4. Review and publication

The automated PR check verifies the format, the frozen input commitments and the scope of the change. It cannot establish who generated a rewrite or whether a score is accurate.

A maintainer matches your upload to the PR, checks the run settings, and independently evaluates eligible submissions on seven detectors and eight writing metrics. We use our own results. You do not need to buy detector credits or send self-reported scores.

The base score combines 70% weighted strict bypass with 30% writing quality. A result at or above the finalist cutoff requires a separate review of the blind preference stage. A maintainer reviews the evidence before merging. A merge records the accepted submission. The leaderboard updates through a separate dated release that preserves previous results. [Maintainer review checklist](docs/submission-review.md)

If you only want to recommend a tool, [suggest a humanizer](https://www.humanizereval.com/suggest-humanizer/) without preparing a run.
