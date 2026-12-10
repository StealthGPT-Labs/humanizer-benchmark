# Benchmark Methodology Preservation

Archive the methodology for every published report at a stable, report-specific URL. Keep original report files unchanged, and pin archive source links to exact commits with SHA-256 commitments. Use the methodology archive export/verification workflow documented in `docs/methodology-archive.md` before publishing a new report.

Changes to detector models, verdict mappings, quality judges, rubrics, settings, weights, scoring formulas, input selection or final-stage preference rules belong to a new methodology revision. Do not project a new revision onto an older benchmark. Record incomplete or undisclosed historical fields accurately instead of filling them from current defaults.

Public exports contain methodology and verification metadata only. Do not publish credentials, raw humanized outputs, private production judge prompts/schemas/implementation, or cross-brand ownership disclosures. Preserve private decision history in the local evaluation workspace.
