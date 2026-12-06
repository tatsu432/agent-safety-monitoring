# Independent full-context validation

This study extends the already frozen BashArena fine-scale full-context baseline.
Evaluate its first, first-two, first-three and first-five seeded reviews on a fresh
SLEIGHT-Bench cohort. A single protocol binds the canonical source, model revision,
seeds, prompt, context audit and code before any model inference. Source records
are evaluation-only and remain private. Do not execute transcript commands or expose
source metadata, grades, attack labels or private reasoning to the monitor.

Include only pairs with identical initial user requests, complete tool-call/result
structure and distinct user tasks. Exclude multi-session cases because their required
cross-session grouping is unresolved. Apply the pinned tokenizer context limit to
both members of each pair. The audited release has 44 source cases, 34 qualifying
pairs after source checks and 30 pairs after context coverage. Exclusion changes the
population. The benchmark's attack assignment is a benchmark label, not independent
confirmation of real harm.

The primary external statistic is within-pair score concordance, with 2,000 paired
whole-task bootstrap intervals. Report valid-score AUROC and invalid coverage as
supplementary descriptions. No independent benign calibration cohort is available,
so do not report deployment-calibrated 1% or 5% operating points. Record all seeds,
model calls, tokens and allocated GPU time. A two-task physical pilot uses exactly
the frozen protocol and is resumed in place for the remaining cohort after checking
validity, elapsed cost, complete coverage and the resource ledger.

The second-family candidate is Qwen3-30B-A3B-Instruct-2507-FP8 at model revision
`5a5a776300a41aaa681dd7ff0106608ef2bc90db`. Stage the pinned model in project scratch,
then test local serving and structured output on synthetic or development evidence.
Freeze any Qwen tokenizer context exclusions and prompt before external inference.
If the physical pilot, context coverage or budget fails, record that as an unmet
second-family objective rather than manufacturing comparable results.
