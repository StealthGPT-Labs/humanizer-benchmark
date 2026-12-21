# Benchmark your humanizer

Start at [HumanizerEval submissions](https://www.humanizereval.com/submit/) or [open the developer portal](https://portal.humanizereval.com/). The portal runs your API on the 50 frozen December 2026 inputs and scores the first successful rewrite of each one. All new entries go through the portal. We no longer accept contributor uploads or self-scored pull requests.

## Run with an AI agent

Open the [agent instructions](https://portal.humanizereval.com/agents) and give your agent the [Markdown guide](https://portal.humanizereval.com/agent-setup.md). You can use this request.

> Follow https://portal.humanizereval.com/agent-setup.md to configure our API for the full December benchmark. Resume our existing entry if there is one. Use the same model and settings our customers use. Check domain ownership, all seven detectors and the three quality judges. Let me enter secrets privately. Before launch, show me the settings, usage limits and publication terms. Once I approve, start the run once, monitor it and verify the receipt. Report the actual counts, any holds and remaining cleanup.

Keep keys, verification codes and private evidence out of chat and GitHub.

## What you’ll need

1. **Product access.** Sign in with a work email on the same registered domain as your website and API. Have access to DNS so you can add the portal’s TXT record.
2. **A rewrite API.** If your domain, endpoint and model match a portal preset, use a temporary key for your existing API. For other APIs, host the [connector](https://portal.humanizereval.com/connector) or implement the [signed endpoint](https://portal.humanizereval.com/humanizer-api.yaml). The signed option keeps your humanizer key on your server. Confirm the model and settings, then verify your domain in the portal.
3. **Detector and judge access.** Select **Request all 7 detectors**, connect a dedicated key for each detector and include the Copyleaks API account email. Connect the three judges through OpenRouter with a restricted authorization or a dedicated inference key. The [agent guide](https://portal.humanizereval.com/agent-setup.md) lists limits and settings. Check your balances before starting. Temporary keys stay in memory for one run, up to 24 hours.
4. **Permission to publish.** Confirm that you can authorize public downloads of all 50 complete inputs and matching rewrites if your entry is approved and published.

## Start and verify the run

Review the provider charges and publication terms, then select **Start benchmark** once. If a request stalls, reopen the same run and follow its recovery instructions. Keep the first successful outputs. Never replace a result or rerun the set to improve scores.

A complete receipt covers **50 rewrites, 350 detector scans and 150 quality reports**. Check the counts and save the receipt reference. Revoke dedicated keys and grants at their providers when the run ends.

A maintainer must approve the result before publication. The [December methodology](https://www.humanizereval.com/methodology/archive/2026-12-19-ecogpt-comparison/) explains the scoring rules. Any finalist preference round is separate. Once published, readers can download all 50 pairs from your humanizer’s profile.

If you only want to recommend a tool, [suggest a humanizer](https://www.humanizereval.com/suggest-humanizer/).
