# Methodology archive

Every published benchmark has a report-specific methodology snapshot. The [website archive](https://www.humanizereval.com/methodology/archive/) and [machine-readable catalog](../methodology-archive/index.json) retain the settings and scoring definitions that applied to that edition. Each archive pins the public report's exact Git commit and records SHA-256 hashes for both the original source files and the exported files.

December 28 adds DetectorProof after the original finalist round. Its overall score is its base score. All 24 earlier scores and original bonuses are unchanged.

December 19 adds 50 EcoGPT outputs to the December 10 edition. Both use the same 50 frozen English inputs, detector and writing-quality rules. The three finalists stayed the same, so the expanded results retain all 450 preference ballots.

The November editions remain separate: the initial release and the Superhumanizer, GPTHuman and Ink additions each have their own snapshot. An addition links to its previous edition without replacing it. Ink's December 4 test uses the November frozen corpus and belongs to that cycle.

| Report date | Methodology page | Saved files |
|---|---|---|
| 2026-12-29 | [December 29, 2026 — DetectorProof website recheck](https://www.humanizereval.com/methodology/archive/2026-12-29-detectorproof-web-recheck/) | [Snapshot](../methodology-archive/2026-12-29-detectorproof-web-recheck/snapshot.json) · [Manifest](../methodology-archive/2026-12-29-detectorproof-web-recheck/manifest.json) |
| 2026-12-28 | [December 28, 2026 — DetectorProof addition](https://www.humanizereval.com/methodology/archive/2026-12-28-detectorproof-comparison/) | [Snapshot](../methodology-archive/2026-12-28-detectorproof-comparison/snapshot.json) · [Manifest](../methodology-archive/2026-12-28-detectorproof-comparison/manifest.json) |
| 2026-12-19 | [December 19, 2026 — EcoGPT follow-up](https://www.humanizereval.com/methodology/archive/2026-12-19-ecogpt-comparison/) | [Snapshot](../methodology-archive/2026-12-19-ecogpt-comparison/snapshot.json) · [Manifest](../methodology-archive/2026-12-19-ecogpt-comparison/manifest.json) |
| 2026-12-10 | [December 10, 2026 — Original 23-humanizer comparison](https://www.humanizereval.com/methodology/archive/2026-12/) | [Snapshot](../methodology-archive/2026-12/snapshot.json) · [Manifest](../methodology-archive/2026-12/manifest.json) |
| 2026-12-04 | [December 4, 2026 — Ink Strong follow-up](https://www.humanizereval.com/methodology/archive/2026-12-04-ink-comparison/) | [Snapshot](../methodology-archive/2026-12-04-ink-comparison/snapshot.json) · [Manifest](../methodology-archive/2026-12-04-ink-comparison/manifest.json) |
| 2026-11-26 | [November 26, 2026 — GPTHuman addition](https://www.humanizereval.com/methodology/archive/2026-11-26-humanizer-comparison/) | [Snapshot](../methodology-archive/2026-11-26-humanizer-comparison/snapshot.json) · [Manifest](../methodology-archive/2026-11-26-humanizer-comparison/manifest.json) |
| 2026-11-18 | [November 18, 2026 — Superhumanizer addition](https://www.humanizereval.com/methodology/archive/2026-11-18-humanizer-comparison/) | [Snapshot](../methodology-archive/2026-11-18-humanizer-comparison/snapshot.json) · [Manifest](../methodology-archive/2026-11-18-humanizer-comparison/manifest.json) |
| 2026-11-17 | [November 17, 2026 — Initial 15-humanizer release](https://www.humanizereval.com/methodology/archive/2026-11-17-humanizer-comparison/) | [Snapshot](../methodology-archive/2026-11-17-humanizer-comparison/snapshot.json) · [Manifest](../methodology-archive/2026-11-17-humanizer-comparison/manifest.json) |
| 2026-10-22 | [October 22, 2026 — Eleven-humanizer comparison](https://www.humanizereval.com/methodology/archive/2026-10-22-humanizer-comparison/) | [Snapshot](../methodology-archive/2026-10-22-humanizer-comparison/snapshot.json) · [Manifest](../methodology-archive/2026-10-22-humanizer-comparison/manifest.json) |
| 2026-09-30 | [September 30, 2026 — Ten-humanizer comparison](https://www.humanizereval.com/methodology/archive/2026-09-30-humanizer-comparison/) | [Snapshot](../methodology-archive/2026-09-30-humanizer-comparison/snapshot.json) · [Manifest](../methodology-archive/2026-09-30-humanizer-comparison/manifest.json) |
| 2026-09-08 | [September 8, 2026 — Four-humanizer comparison](https://www.humanizereval.com/methodology/archive/2026-09-08-humanizer-comparison/) | [Snapshot](../methodology-archive/2026-09-08-humanizer-comparison/snapshot.json) · [Manifest](../methodology-archive/2026-09-08-humanizer-comparison/manifest.json) |
| 2026-09-07 | [September 7, 2026 — StealthGPT Super](https://www.humanizereval.com/methodology/archive/2026-09-07-stealthgpt-super/) | [Snapshot](../methodology-archive/2026-09-07-stealthgpt-super/snapshot.json) · [Manifest](../methodology-archive/2026-09-07-stealthgpt-super/manifest.json) |

## What is preserved

A snapshot includes the published input-selection description, sample counts, detector settings and resolved versions where recorded, verdict rules, quality definitions, weights, aggregation formulas and limitations. Public reports without an explicit methodology version retain “Not recorded in original report”; missing historical judge IDs and settings are not filled with today's defaults.

`readme.md` preserves the original report's methodological text. The export omits administrative identity lines. `summary.json` preserves methodological metadata and detector versions while omitting aggregate result rows and administrative attribution. `methodology.json` is included when the original report contains one. `snapshot.json` combines this metadata, and `manifest.json` lists the source and exported hashes. Projection metadata explains the differences between original and exported bytes. The index records the manifest's hash externally, because a file cannot contain its own hash.

Original reports, inputs, scores and verification commitments are never edited by the exporter. Raw humanized outputs, credentials, production prompts, internal evaluation schemas and private implementation details are excluded. The exporter rejects credential-shaped content and private payload fields before writing files.

### December 10 website archive

The existing [December 10 snapshot](../methodology-archive/2026-12/) was first published on the website at the stable ID `2026-12`. It retains its [original website source commit](https://github.com/StealthGPT-Labs/benchmark-website/tree/5ad61c09175e8ff7309639f9a08d8cf2d8c330f5/public/data/2026-12). The archive verifier reproduces this edition offline from the [immutable import](https://github.com/StealthGPT-Labs/humanizer-benchmark/commit/b006ad976fcf41183232d51ca06f8b2b5ce30b87) and checks all nine evidence files against the website manifest. All new reports use dated slugs.

## Publish a new benchmark

1. Freeze the methodology before running. Give any changed detector model, verdict mapping, judge, quality definition, weight, aggregation rule, input-selection rule or preference-bonus rule a new revision. Keep planning snapshots separate from completed reports.
2. Save the completed public report in `reports/YYYY-MM-DD-description/`, including its `README.md`, `data/summary.json` and, where applicable, `data/methodology.json`. Commit those files locally to obtain a complete source commit SHA. Do not publish the release yet.
3. Add an entry to `scripts/methodology_archive_sources.json` with the report ID, exact full source commit, report date, corpus cycle, label and description. An extension may also record its verified `previousEditionId` and `changeSummary`.
   Keep pinned source commits in Git history when merging. A squash or rebase that replaces a pinned commit breaks offline verification.

4. Export the snapshots and website mirror:

   ```sh
   python3 scripts/archive_methodology.py export --all --archived-at YYYY-MM-DD --mirror /absolute/path/to/benchmark-website/public/methodology-archive
   ```

5. Run the release checks before publishing either repository:

   ```sh
   python3 -m unittest discover -s scripts -p 'test_*.py' -v
   python3 scripts/archive_methodology.py verify --repository . --require-report-coverage
   python3 scripts/archive_methodology.py verify --repository . --archive-root /absolute/path/to/benchmark-website/public/methodology-archive --require-report-coverage
   ```

6. Include the new archive files, catalog and website mirror in the release. The archive page is `https://www.humanizereval.com/methodology/archive/{report-id}/`; the JSON files are under `/methodology-archive/{report-id}/`. The website builds one stable page per catalog entry.

The exporter is append-only. Identical reruns preserve every existing report byte, its original `archivedAt` date and its index entry. The catalog's `updatedAt` advances only when a new report is appended. A changed source, projection, descriptor or existing file causes an error; the tool never silently repairs or overwrites it. To correct or change an already archived methodology, create a separately identified revision and retain the earlier archive. There is no force-overwrite option.

`verify` checks SHA-256, byte counts, listed files, manifest/index agreement and, with `--repository`, reproduces every export from its pinned Git objects. `--require-report-coverage` additionally fails when any report containing both a README and summary has no archived entry. Run it as a publication gate so a new report cannot be forgotten. The [Methodology archive workflow](../.github/workflows/methodology-archive.yml) automatically runs the full verifier test suite and source/coverage checks on every pull request and push to `main`. It checks out full Git history so pinned source commits can be verified, and uses no paid APIs or API credentials.

## Upcoming methodology

The [next benchmark plan, revision 1](../methodology-plans/2026-12-09-next-benchmark-r1/) records the selected future rules separately. It is a planning snapshot, is not a completed benchmark, and does not change any historical edition. Future planning changes require another dated revision.
