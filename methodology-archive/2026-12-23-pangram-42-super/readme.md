# StealthGPT Super on Pangram 4.2

On December 23, 2026, Pangram 4.2 labeled 47 of 50 new StealthGPT Super rewrites Human, two Mixed and one AI. The strict bypass rate was 94%.

## What we tested

We used all 50 frozen English inputs from the December 10 benchmark, including the corrected sample 034. The inputs contained 25,915 words. We generated one new Super rewrite per passage in Quality mode with rephrasing enabled and plain-text output. All 50 succeeded on the first attempt. Together they contained 27,652 words.

## How we counted a pass

We saved all 50 rewrites before submitting them in a single batch to Pangram. We checked every returned version against 4.2 and matched each verdict to its saved output. Each document labeled Human counted once. Mixed and AI counted as failures. Dividing 47 by 50 gives 94%.

## How to compare the results

Pangram 4.1 labeled 48 of 50 December 10 rewrites Human. The source passages and Super settings were the same, but the rewrites were different. The two runs cannot isolate the effect of changing the detector. This follow-up leaves the December leaderboard unchanged.

The methodology file records the SHA-256 hashes for the inputs, frozen rewrites, detector results and completed evaluation. No quality judges, preference votes or other detectors were used.
