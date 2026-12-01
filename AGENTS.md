# HumanizerEval Benchmark Harness Agent Rules

## Mandatory Brand Separation & Integrity Rules

All AI coding agents and spawned subagents working in this repository MUST follow these rules:

1. **Strict brand separation (no cross-brand ownership disclosures).**
   - Never inject copy, report headers, or documentation disclosing or editorializing ownership relationships between `HumanizerEval` (`humanizereval.com`), `StealthGPT` (`stealthgpt.ai`), `Humanizer` (`humanizer.tech`), or `StudySim` (`studysim.ai`) unless explicitly instructed by the user.

2. **No unsolicited caveats or policy lectures.**
   - Report measured detector and quality evaluation metrics objectively without injecting unrequested `"provisional"` disclaimers or AI-use policy lectures.

3. **Never commit secrets to `.codex/config.toml` or tracked config files.**
   - Keep API tokens and MCP `Authorization` headers in user-level config (`~/.codex/config.toml`) or untracked `.env*` files—never in git-tracked repository files.
