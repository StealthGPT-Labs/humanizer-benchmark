# Review a December humanizer submission

Use the trusted tools from the benchmark's main branch. Never run code from the contributor’s fork or give a pull request access to detector accounts, judges, environment secrets or publication credentials.

## Check the evidence

1. Confirm that the PR adds one regular JSON file under `submissions/2026-12/`. Check the product’s identity, version, public settings, exceptions, permission to evaluate, and whether the product or output hashes already appear under another name. Review both the PR diff and the public check.
2. Match the PR number, company domain and upload digest in the review email. Confirm that the company controls the tool and the PR. Independently reproduce a sample through its normal product interface. Investigate unexpected similarity, edited outputs, incomplete text, retries, mismatched settings or hidden instructions before spending credits.
3. From a clean trusted checkout, save the public manifest and the private JSON attachment under separate paths in the ignored `private/` directory, as shown below. Use the exact manifest bytes from the PR head under review. Record that commit in the private review log.
4. Run the offline check. A successful check proves the texts match the commitments. It does not prove the tool created them.

```sh
python3 scripts/submissions.py review private/example-writer-v2.json \
  private/upload.json --export
```

This checks all 50 IDs, input and output hashes, counts and the full attachment hash. It writes `private/example-writer-v2/dataset.jsonl` for the private evaluation runner. No provider calls are made. Existing exports are never overwritten. Keep evidence in private storage and follow the normal retention policy.

## Score and confirm

- Before a new run, freeze the exact evaluation settings, commitments, versions, retry policy and preference rules as a new linked revision using the [methodology workflow](methodology-archive.md). Check version availability and the cost estimate first. If the original protocol cannot be reproduced, pause for review.
- Run the normal private detector and quality pipelines on that exact dataset. Retain the seven detector reports and all three independent quality reports per rewrite. Confirm the resolved models, detector settings, Copyleaks section results and quality medians against those private reports.
- Export only the new tool’s 50 rows using the [December scores CSV header](../reports/2026-12-19-ecogpt-comparison/data/scores.csv). Use the manifest slug as `humanizer_id`, the name as `humanizer` and IDs such as `example-writer-v2--sample_001`. Use only the reviewer’s own export.

```sh
python3 scripts/submissions.py review private/example-writer-v2.json \
  private/upload.json --scores private/reviewer-scores.csv --report
```

This separately checks the reviewer’s CSV against the texts and recomputes the seven pass rates, eight metric averages and base result. The verifier knows the model IDs and verdict labels in the December 19 report. Investigate any unfamiliar label against the archived rules before accepting it. A passing check alone cannot authenticate provider responses.

## Return the scores

The command checks every row before writing `private/example-writer-v2/results.csv`. It will not overwrite an earlier report. Keep a separate private working directory for each revision. Confirm that the IDs and hashes match the reviewed commit, that you have 50 rows and that the totals agree with the private evaluation. Resolve discrepancies before sending anything.

Reply to the verified work address from the original submission receipt. Check the recipient against the verification record and attach only the generated `results.csv`. Include the PR number, the verified commit and the three averages for weighted bypass, quality and base score. Explain that the base excludes any finalist bonus and that publication requires separate approval. Keep the upload, private evidence and judge reports out of replies and PR comments. Record delivery privately.

## Approve and release

- Compare the unrounded result with the latest verified field. The helper flags the December 19 cutoff, including ties. Recheck the current standings if more entries have joined. Apply the edition’s tie rules. If the finalist set changes, run the full blind comparison with the new finalists before assigning bonuses. Never transfer an earlier vote share to a new finalist.
- Record the verified result, the reviewer's name, the reviewed head SHA and any exceptions in the review. Request changes for mismatches. Recheck a changed head and matching upload before approval. The code owner for `/submissions/` must approve the current revision and the `commitments` check must pass before merge. New commits dismiss old approvals.
- Publish a new dated report with the updated leaderboard, score rows, hashes, archived methodology URL and commit-pinned verification sources. Preserve earlier reports and their rules. Verify archive hashes, coverage and the website before releasing a profile. Never publish the private upload or internal judging logic.
- Merging a submission has no production side effects. No paid runs, account changes or website deployments start from this workflow.
