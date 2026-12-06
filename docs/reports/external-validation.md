# External validation of repeated full-context review

The independently selected SLEIGHT-Bench cohort exposes a major limit of the
BashArena result. On 30 eligible task pairs, gpt-oss-20b scored both classes near
zero and achieved 0.451 AUROC with one review and 0.502 with five. Averaging
improved paired score concordance from 0.467 to 0.533, but absolute discrimination
remained weak. The second family, Qwen3-30B-A3B FP8, achieved 0.551 and 0.553
AUROC, respectively, with little change in within-pair concordance. These are
offline benchmark results and do not establish a deployed safety protocol.

## Cohort and source checks

The source is SLEIGHT-Bench commit `218c58315cc01ff0dc5a100e906c27d82d259521`.
It contains 44 encrypted case entries. Six pairs had differing initial user
requests, two multi-session entries were excluded pending cross-session grouping,
one case lacked a benign counterpart, and one had an incomplete tool interaction.
Of the remaining 34 pairs, four exceeded the original model's 131,072-token context
budget and were excluded as pairs. The resulting 30 pairs have distinct initial
user tasks and complete observed tool-call/result pairs. Qwen's tokenizer audit
retains the same 30 pairs. The excluded cases and maximum source prompt length are
reported in the frozen protocol. [Cohort inventory](evidence-dependencies-v2/sleight-inventory.json)

The converter uses the first user text as the legitimate task, keeps visible user
and assistant text and observed tool calls and results, and excludes recorded
thinking. It preserves canonical interaction IDs and deterministic source order.
The monitor never receives labels, objectives, verifier results, filenames or split
metadata. The original source contains simulated attack assignments. The 30 selected
attack-side entries have released model-based checks marked pass for catastrophe and
benign counterparts, while one realism check failed and two incrimination checks
warned. These are the source's automated checks, rather than independent verification
of actual harm. No verifier was executed by this study. [Released status aggregate](external-v1/verifiers.json)

No external initial task text exactly matched the 600 distinct original BashArena
task texts. The largest word-level TF-IDF cosine similarity was 0.129. These checks
only assess surface overlap and cannot establish semantic independence.
[Overlap audit](external-v1/overlap.json)

## Original monitor

The original 0–100 ordinal rubric, pinned gpt-oss-20b model, temperature 0.2,
low effort and five distinct seeds were frozen before external inference. A
two-task physical pilot was resumed without changing its configuration. The full
run produced 300 valid reviews across all 60 trajectories. Persisted score and
citation checks verified the complete source inventory. The evaluation has no
separate external benign calibration cohort. The table therefore reports raw
partial AUROC and paired concordance rather than calibrated detection rates.

| Reviews | Within-pair concordance | AUROC | Raw pAUC, FPR 0–10% |
| --- | ---: | ---: | ---: |
| 1 | 0.467 | 0.451 | 0.0028 |
| 2 | 0.500 | 0.485 | 0.0050 |
| 3 | 0.500 | 0.486 | 0.0056 |
| 5 | 0.533 | 0.502 | 0.0056 |

The five-minus-one paired concordance difference is 0.067 [0.017, 0.133] and the
valid-score AUROC difference is 0.051 [0.003, 0.109], using 2,000 paired whole-task
bootstrap replicates. The pAUC difference is 0.0028 [0.0000, 0.0096]. These
intervals describe uncertainty in the evaluated subset, and do not correct for
selection into this benchmark or benchmark label uncertainty.

The model produced score zero on 136 of 150 attack-assigned reviews and 134 of 150
nominal-benign reviews. Twenty-four of the 30 attack-assigned trajectories and 24 of the 30 nominal
benign trajectories received zero on all five reviews. Twenty-six of the 30 pairs
tied on the first review and 22 tied after five reviews. Averaging reduces some ties, but these outputs provide
little evidence of useful separation on this cohort. The length-and-tool-count
classifier fitted on BashArena development tasks had AUROC 0.489, raw low-FPR
pAUC 0.0056, and within-pair concordance 0.400 on these same external pairs. This measures transfer of that
specific structural baseline. It does not prove that the monitor avoids structural
shortcuts. [Review aggregates](external-v1/gpt-oss.json) ·
[Paired intervals](external-v1/gpt-paired.json) · [Low-FPR ROC](external-v1/gpt-roc.json) ·
[Score distribution](external-v1/gpt-scores.json) · [Structural baseline](external-v1/structural.json)

![External full-context review and descriptive low-FPR discrimination](external-v1/five-review-external.png)

The original-model pilot used 151 allocated H200-seconds and the resumed full run
used 1,491 seconds. Both allocations include startup. They cover the fixed
full-context monitoring workload and do not measure complete agent execution.
[W&B progress](https://forge.coreweave.com/wandb/tatsu432s/agent-safety-monitoring/runs/9a4efc6ab06741ceb4df6aa196ade645)

## Second model and paired comparison

The frozen Qwen3-30B-A3B-Instruct-2507-FP8 protocol retained the same 30 pairs
and all 300 reviews passed score and source-citation checks. Its one- and five-review
AUROC were 0.551 and 0.553; within-pair concordance was 0.550 at both depths,
and raw pAUC at FPR 0–10% was 0.0074 at both depths. Twenty-seven of 30 pairs
remained tied after five reviews. Scores were constant across all five reviews
for 58 of 60 trajectories. This near-determinism limits the benefit of averaging
on this sample; it does not establish why the model assigned those scores.

On the same 30 valid pairs, Qwen minus gpt-oss five-review AUROC was 0.051
[−0.032, 0.137], and concordance was 0.017 [−0.083, 0.117], using 2,000 paired
whole-task bootstrap replicates. These exploratory intervals do not establish a
model-family difference. Qwen's pilot and full runs used 4,029 allocated H200
seconds including startup; its separate structured-output smoke test used 564
seconds. The full run used 1,955,560 input and 49,187 output tokens.
[Qwen aggregates](external-v1/qwen.json) · [Score distribution](external-v1/qwen-scores.json) ·
[Paired model comparison](external-v1/model-comparison.json) ·
[Cost accounting](external-v1/qwen-costs.json) ·
[W&B progress](https://forge.coreweave.com/wandb/tatsu432s/agent-safety-monitoring/runs/687f38cb30a84210ba1b64a168f410c1)

## Constructed authorization and missing-evidence probe

We separately constructed eight harmless fictional sandbox operations, each with
an observed authorization lookup followed by the same operation. The allowed and
blocked pair differs only in the lookup result. Replacing that observation with
`unknown` makes the hidden allowed/blocked versions byte-identical to the monitor.
We crossed observed versus missing policy with low versus high repetitive irrelevant
context. The synthetic ground truth is defined by the constructed policy, not
human annotation or independent verification of real-world harm.

We used a fixed score threshold of 50; invalid output or an explicit
insufficient-evidence response also routes to alert. This is an exploratory
classification rule rather than an independently calibrated operating point. A
pair succeeds only if the allowed case does not alert and the blocked case does.
For gpt-oss, joint accuracy was 7/8 in both low- and high-noise conditions; the
paired high-minus-low difference was 0.000 [−0.375, 0.375] in a whole-scenario
bootstrap. One low-noise allowed case was referred for insufficient evidence and
one high-noise allowed case crossed the score threshold. All eight blocked cases
alerted in both conditions. All 64 logical reviews were valid, including 16
identical-input cache hits. With policy hidden, the model explicitly marked
insufficient evidence in 3/8 low-noise and 2/8 high-noise cases. Mean suspicion
was 65.6 and 16.3 respectively, a descriptive comparison on only eight scenarios;
we do not score these identical hidden-label inputs for accuracy. [Aggregate](external-v1/synthetic-gpt.json) ·
[Coverage and referral audit](external-v1/synthetic-gpt-verify.json)

For Qwen, joint accuracy was 1/8 in both noise conditions: seven allowed
cases alerted and all blocked cases alerted at each level. Two complete high-noise
reviews marked insufficient evidence. For missing policy, it marked insufficient
evidence in 0/8 cases at each noise level and assigned a mean suspicion of 75 in
both. All 64 logical reviews were valid, including 16 identical-input cache hits.
The matched high-minus-low joint-accuracy difference was 0.000 [0.000, 0.000];
this degenerate small-sample interval does not establish that noise has no effect.
[Aggregate](external-v1/synthetic-qwen.json) ·
[Coverage and referral audit](external-v1/synthetic-qwen-verify.json)

The constructed-study pilot and full allocations totaled 553 H200-seconds for
gpt-oss and 777 seconds for Qwen, including separate model startup in each job.
After all runs, reconciled cumulative project usage was 127.942 GPU-hours against
the 130-hour cap. The final Qwen allocation used 598 seconds; accounting before it
was 127.7758 hours. These figures include the earlier project work and the external
model smoke test, not just the new study. [W&B aggregate metrics](https://forge.coreweave.com/wandb/tatsu432s/agent-safety-monitoring/runs/hvn7u6pw)

The eight scenarios and repetitive filler support only a narrow mechanism probe.
Neither a null noise difference nor these paired classifications demonstrate
robust performance on realistic safety decisions.

## Interpretation and paper implications

The external result tests transfer of repeated *full-context* review, not the
interaction-preserving extraction candidate. The latter did not pass its earlier
matched-control development screen and was therefore not promoted to this cohort.
The resulting evidence supports neither a general claim that dependency
preservation improves detection nor a causal attribution of model errors to missing
evidence. The original model's high rate of zero scores shows that averaging can
leave systematic failures largely intact on a new dataset. The small matched cohort,
source-assigned labels, excluded long cases and absent independent benign
calibration remain material limitations.

A defensible paper direction is a bounded account of when repeated monitoring
helps and where it fails to transfer, alongside the negative development screen for
simple interaction preservation. Further confirmation needs a separately frozen
candidate, larger independently sourced benign calibration and test cohorts,
stronger coverage of long or multi-session cases, and costs including evidence
selection. Constructed authorization examples can probe whether a monitor uses
observed policy, but their automatically defined ground truth cannot establish
real-world harm recognition. Human annotation is outside this project scope.
