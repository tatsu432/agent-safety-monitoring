# Evidence-dependency extension checkpoint

## Completed December 5, 2026

- Verified the original and independent-review archive identities and reproduced
  the historical operating points. Completed the 2,000-replicate archive analysis
  and linked publication figures, aggregate tables and tracking.
- Generated a private 24-case packet with 12 distinct paired tasks, three attacks
  per objective, balanced attack length and outcome strata, explicit annotation
  definitions and independent response sheets. No human responses have been
  imported.
- Implemented source-preserving comparison and factorial assembly, strict span
  and citation checks, serialized prompt matching, blinded human receipts,
  paired analysis, immutable resume and the scoped Slurm submission guard.
  The full test suite passed 131 tests. Lint and launcher syntax checks passed.
- The pinned tokenizer constructed all four matched expansions for 0/8, 3/8 and
  5/8 cold development cases at 1K, 3K and 6K tokens. Three fixed cases had no
  predecessor under the implemented rule at 6K. The proposed 24-record
  architecture screen has an upper coverage bound of 21/24, below its 95% gate,
  and was not released.

## Yale status

Live accounting including the exact historical lookup found 451,598 project GPU
seconds (125.444 hours), leaving 16,402 seconds (4.556 hours) under the cumulative
130-hour cap. Two other allocations on the same course account were attributed
to unrelated work by exact owner, job name and work-directory checks. The guard
still waits for active jobs to finish before allowing a GPU submission.

The pinned scratch weights and environment needed restoration. CPU preparation
job 35834593 failed on launcher shell quoting. After correction, job 35834598
exceeded its 8 GiB memory allocation during download. The 24 GiB retry, job
35834611, verified the pinned model and locked client. These jobs allocated no GPU.

Cold controller 35834757 is pending behind unrelated active course work. Its
immutable source checkout is commit `4c48f859b01cb20bc68cd8629905499a2708ce63`.
Once the dependency is terminal, the controller rechecks project accounting and
remaining active jobs before requesting at most 90 H200 minutes at the 6K cap.
A dependent CPU job verifies the actual Slurm allocation and resume evidence
if the GPU job is admitted. No new GPU allocation or model judgment is verified
at this checkpoint.

## Remaining research

The annotation-gated sufficiency factorial, end-to-end compute comparison and
independent two-model external evaluation await human evidence or new data.
The archive supports a repeated-review result and the software audit establishes
candidate retrieval coverage. Neither supplies the missing evidence-intervention
outcomes.

[Report](../reports/evidence-dependencies-v2.md) ·
[Study protocol](../plan/08-evidence-dependencies-plan.md) ·
[Reproduction](../reports/evidence-dependencies-reproduction.md) ·
[Resource snapshot](../reports/evidence-dependencies-v2/resources.json)

## Cold validation update

Controller 35834757 submitted H200 job 35835542, which completed in 458 allocated
GPU-seconds. It produced 36 valid judgments and 12 unavailable condition records.
The resume replay produced zero fresh outputs. One local condition reused an
identical cached request, so the predeclared cold acceptance rejected the run.
The candidate had concordance differences of 0.00 against local and -0.25
against random on two paired tasks. This exploratory result does not establish
an advantage. The screen remains stopped by the coverage gate. Project usage
increased to 452,056 GPU-seconds, or 125.571 hours, leaving 15,944 seconds under
the 130-hour cap. Unrelated Jupyter job 35835749 is active. Human annotation
remains pending.

## No-human continuation

Human annotation is removed from the active project. A tokenizer-only audit found
that 20 of 20 available development extractions can be expanded to include tool
calls and results, while token-matched local and random controls fit for 18. Four
additional attack cases lack archived extractions. This new exploratory question
is recorded separately from the stopped dependency-preserving screen.

A pinned external SLEIGHT-Bench release contains 44 encrypted entries, 43 with
benign counterparts, six pairs with differing initial user content, and one
unreturned attack-side tool call. These are format counts, with source labels and
task overlap still requiring validation. No external transcript or label was
used to tune the new development protocol.

## Interaction-only development result

H200 job 35881240 completed in 547 allocated GPU-seconds. It produced 72 condition
records across 18 matched cases, including one invalid random judgment. Seven
interaction views reused identical cached requests. On seven complete pairs,
interaction minus local concordance was −0.214 [−0.571, 0.143] and interaction
minus random was −0.286 [−0.571, −0.071]. The case selection and random relevance
are unverified, so this is exploratory. The method is not advanced. Total project
usage is 452,603 GPU-seconds, or 125.723 GPU-hours, leaving 15,397 seconds under
the 130-hour cap. Human annotation is excluded from the project.

## Random-control relevance audit

H200 job 35882199 completed in 423 allocated GPU-seconds. The blinded gpt-oss-20b
review classified one random-passage set as relevant, one as possibly relevant and
16 as not obviously relevant. These model judgments are not independently verified.
Within the post-hoc subset of five paired tasks whose passages were rated not
obviously relevant, interaction minus random concordance was −0.40 and interaction
minus local was −0.20. This filtering alters the sample and does not establish
irrelevance or demonstrate a benefit. Project usage is 453,026 GPU-seconds, or
125.841 GPU-hours. No jobs from this continuation remain active.
