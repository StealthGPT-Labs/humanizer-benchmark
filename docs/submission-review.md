# Review a self-scored December submission

Use a trusted checkout of the benchmark's main branch. Never run code from the applicant's fork or give PR workflows access to credentials. The applicant supplies all 50 results. The normal independent audit covers **5 of 50** text pairs selected without replacement after the submission is fixed.

## 1. Check every submission offline

1. Require one new regular file under `submissions/2026-12/`, an up-to-date branch and a passing `commitments` check. Confirm the tool, public version, settings, permissions, exceptions and product identity. Check for duplicate entries and retries. Match the PR number, sender domain and attachment hash from the review inbox.
2. Store the exact public manifest bytes from the current PR head as `private/example-writer-v2.json` and the original private attachment as `private/upload.json`. These paths assume a separate reviewer checkout. Capture the PR head commit in the private review log. Verify the company controls the product and the PR.
3. Run the local verifier below. It checks the frozen sources, exact output hashes, package, all score observations and the rubric commitment. It recalculates all 50 rows, including the detector flags, three-judge medians, quality scores and base results. It cannot authenticate the provider responses.

```sh
python3 scripts/submissions.py review private/example-writer-v2.json \
  private/upload.json --report
```

The recalculated report is `private/example-writer-v2/results.csv`. Keep it private. Save a separate review directory for each revision. Never forward the raw upload, score sheet or internal evidence.

## 2. Lock the audit before spending credits

From the trusted checkout, substitute the PR number in the following commands. Check the head against the manifest you downloaded. The draw uses the operating system's random source. It binds the five selected pairs to the reviewed commit, private package and score hashes. Repeating the command in the same directory reuses the draw. A changed revision is rejected.

```sh
HEAD_SHA=$(gh pr view 123 --repo StealthGPT-Labs/humanizer-benchmark --json headRefOid --jq .headRefOid)
python3 scripts/submissions.py review private/example-writer-v2.json \
  private/upload.json --head "$HEAD_SHA" --draw
```

Store the resulting draw hash in the private review log before examining the selected evidence. Preserve `private/example-writer-v2/audit/draw.json`. Never redraw to obtain a preferred sample. Keep the five IDs confidential until the review closes. Do not give the auditor the submitted grades before independent scoring.

Before running any checks, record the community protocol as a new revision under the [methodology workflow](methodology-archive.md). Pin the versions, public rubric hash, settings, weights, input and output commitments, random selection method, audit size, retry and discrepancy rules, and finalist policy. Preserve earlier editions. If any required model is unavailable, pause for a methodology decision.

## 3. Rerun only the five selected pairs

Use `private/example-writer-v2/audit/pairs.csv` for independent checks and the blank `scores.csv` beside it for your results. Confirm the saved outputs are consistent with the claimed product and settings, including by reproducing a sample. Use the submitted rewrites for the scored checks. Follow the same [community scoring instructions](community-scoring.md) as the applicant.

- Run the seven detectors for each selected output, including the Copyleaks section check. Retain the provider evidence privately. This uses 35 detector scans.
- Run three independent quality grades per pair under the public community prompt. This uses 15 judge calls. The first command previews missing evaluations. The second spends reviewer credits after you confirm the budget and settings.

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

A difference gives a failing exit status and the affected fields. Hold approval. Even a formatting difference or variation between judge runs can trigger review. Inspect the original reports, request redacted receipts and document the cause and resolution. If needed, approve a separate budget for additional samples selected from the remaining pairs. Never discard an unfavorable observation. Reject unverifiable entries or request a corrected submission, then verify its new commit and matching attachment. A clean sample does not establish that every provider response is genuine.

The submission code owner must approve the current head. Record the reviewed commit, reviewer, checks completed and any decisions. Changes dismiss stale approvals. Keep private evidence out of GitHub. Do not apply a blind preference bonus from an earlier finalist set. Review the current unrounded cutoff and ties before any separate finalist stage.

A merge records the submission only. No paid checks, official scores or leaderboard updates run on merge. Publish accepted results through a dated release with a clear contributor-scored, sample-checked label, the number of samples audited, public commitments, separate archived rules and pinned sources. Verify report coverage and archive hashes before publication.
