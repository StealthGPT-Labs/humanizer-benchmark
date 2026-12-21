# Historical review of self-scored December submissions

**For maintainers reproducing an earlier review only.** This checklist applies only to the retired upload process and its five-pair audit. The [developer portal](https://www.humanizereval.com/submit/) now runs the benchmark for new entries. See [current instructions](../CONTRIBUTING.md), [agent setup](https://portal.humanizereval.com/agents) or the [Markdown guide](https://portal.humanizereval.com/agent-setup.md).

<details>
<summary>Show the archived maintainer checklist</summary>

Use a trusted checkout pinned to the [historical review tools](https://github.com/StealthGPT-Labs/humanizer-benchmark/blob/491a2513c6a496d694f7d4d65f8ceb52b73e20b3/docs/submission-review.md). Never run code from the applicant's fork or give PR workflows access to credentials. The applicant supplies all 50 results. The normal independent audit covers **5 of 50** text pairs selected without replacement after the submission is fixed.

## 1. Check every submission offline

1. Require one new regular file under `submissions/2026-12/`, an up-to-date branch and a passing `commitments` check. Confirm the tool, public version, settings, permissions, exceptions and product identity. Check for duplicate entries and retries. Match the PR number, sender domain and attachment hash from the review inbox.
2. Store the exact public manifest bytes from the current PR head as `private/example-writer-v2.json` and the original private attachment as `private/upload.json`. These paths assume a separate reviewer checkout. Capture the PR head commit in the private review log. Verify the company controls the product and the PR.
3. Check that both the PR and the verified upload authorize publication of all 50 full text pairs on this humanizer’s profile. Record the permission privately against the PR head and upload hash. If permission is missing, unclear or withdrawn, hold approval and publication until resolved. Recheck permission for each revision.
4. Run the local verifier below. It checks the frozen sources, exact output hashes, package, all score observations and the rubric commitment. It recalculates all 50 rows, including the detector flags, three-judge medians, quality scores and base results. It cannot authenticate the provider responses.

```sh
python3 scripts/submissions.py review private/example-writer-v2.json \
  private/upload.json --report
```

The recalculated report is `private/example-writer-v2/results.csv`. Keep it private. Save a separate review directory for each revision. Never forward the raw upload, score sheet or internal evidence.

## 2. Lock the random sample

From the trusted checkout, substitute the PR number in the following commands. Check the head against the manifest you downloaded. The draw uses the operating system's random source. It binds the five selected pairs to the reviewed commit, private package and score hashes. Repeating the command in the same directory reuses the draw. A changed revision is rejected.

```sh
HEAD_SHA=$(gh pr view 123 --repo StealthGPT-Labs/humanizer-benchmark --json headRefOid --jq .headRefOid)
python3 scripts/submissions.py review private/example-writer-v2.json \
  private/upload.json --head "$HEAD_SHA" --draw
```

Store the resulting draw hash in the private review log before examining the selected evidence. Preserve `private/example-writer-v2/audit/draw.json`. Never redraw to obtain a preferred sample. Keep the five IDs confidential until the review closes. Do not give the auditor the submitted grades before independent scoring.

Before running any checks, record the community protocol as a new revision under the [methodology workflow](methodology-archive.md). Pin the versions, public rubric hash, settings, weights, input and output commitments, random selection method, audit size, retry and discrepancy rules, and finalist policy. Preserve earlier editions. If any required model is unavailable, pause for a methodology decision.

## 3. Rerun only the five selected pairs

Use `private/example-writer-v2/audit/pairs.csv` for independent checks and the blank `scores.csv` beside it for your results. Confirm the saved outputs are consistent with the claimed product and settings, including by reproducing a sample. Use the submitted rewrites for the scored checks. Follow the same [historical scoring instructions](https://github.com/StealthGPT-Labs/humanizer-benchmark/blob/491a2513c6a496d694f7d4d65f8ceb52b73e20b3/docs/community-scoring.md) as the applicant.

- Run the seven detectors for each selected output, including the Copyleaks section check. Retain the provider evidence privately. This uses 35 detector scans.
- Run three independent quality grades per pair under the public community prompt. This uses 15 judge calls. The first command previews missing evaluations. Confirm the account limits and settings before running the second command.

```sh
python3 scripts/community_judges.py --audit-dir private/example-writer-v2/audit
python3 scripts/community_judges.py --audit-dir private/example-writer-v2/audit --run --limit 15
```

Record the provider reports and receipts before comparing. From the same checkout, compare the locked IDs, hashes, models, human scores, verdicts, section flags and individual grades.

```sh
python3 scripts/submissions.py review private/example-writer-v2.json \
  private/upload.json --head "$HEAD_SHA" --compare
```

## 4. Resolve differences before approval

A difference gives a failing exit status and the affected fields. Hold approval. Even a formatting difference or variation between judge runs can trigger review. Inspect the original reports, request redacted receipts and document the cause and resolution. If needed, document and approve an expanded audit before drawing additional pairs from the remaining set. Never discard an unfavorable observation. Reject unverifiable entries or request a corrected submission, then verify its new commit and matching attachment. A clean sample does not establish that every provider response is genuine.

The submission code owner must approve the current head. Record the reviewed commit, reviewer, checks completed and any decisions. Changes dismiss stale approvals. Keep private evidence out of GitHub. Do not apply a blind preference bonus from an earlier finalist set. Review the current unrounded cutoff and ties before any separate finalist stage.

## 5. Release the individual data pack

A merge records acceptance. It does not run provider checks or publish a leaderboard update. Publish the approved entry in a dated release. Identify the result as contributor-scored with sample verification, state how many pairs were audited and include the public commitments, archived rules and pinned sources. Verify report coverage and archive hashes.

1. Confirm the release matches the approved commit, verified upload hash and recorded publication permission. Withhold the release if any of these checks fail.
2. Prepare a separate download for that humanizer using the complete verified set. Include all 50 frozen inputs and their exact matching rewrites. Compare every sample ID, source hash and output hash with the approved manifest. The five-pair audit file is incomplete for this purpose.
3. Keep raw texts out of GitHub, including PRs and release attachments. Keep the original upload, individual judge reports, reviewer notes, credentials and contact details private.
4. Test the download on the humanizer’s own page before release and again on the live site. Confirm that all 50 pairs match the approved entry and the download contains no other tool’s records.

</details>
