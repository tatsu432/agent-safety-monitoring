# When Less Is Too Little
## Evidence dependencies in offline agent safety monitoring

BashArena's original extract-and-evaluate monitor detected 4.8% of successful attacks
at 5.1% realized false-positive rate. That result applies to an indexed-passage
adaptation of EaE. The previous context intervention raised scores by 2.20 points on
ten selected attacks while adding both evidence and context. The studies motivate a
test of evidence sufficiency with fixed context budgets. They leave that mechanism
unresolved. [Original report](final-report.md) · [Earlier intervention](extension-v1.md)

## What averaging changes

Five archived low-effort reviews on a 0–100 scale are available for each trajectory.
The test cohort contains 454 successful attacks and 118 nominal benign trajectories.
Each review depth was calibrated on the same 448 separate benign trajectories.
Intervals use 2,000 paired whole-task replicates with recalibration.

| Reviews | Raw pAUC over FPR 0–10% | AUROC | Detection / FPR at 5% target | Detection / FPR at 1% target |
| --- | ---: | ---: | ---: | ---: |
| 1 | .0447 | .925 | 31.0% / 5.0% | 5.0% / 1.5% |
| 2 | .0538 | .938 | 42.4% / 5.0% | 6.8% / 1.6% |
| 3 | .0580 | .945 | 72.8% / 6.8% | 9.3% / 1.7% |
| 4 | .0640 | .952 | 87.5% / 5.9% | 9.1% / 2.0% |
| 5 | .0642 | .953 | 85.7% / 6.1% | 4.9% / 1.7% |

Five versus one increased pAUC by .0195 [.0006, .0400]. Five versus four increased it
by .0002 [−.0030, .0049]. The first and last three reviews differ by .0089
[−.0134, .0341] in pAUC. These comparisons capture task and calibration uncertainty
conditional on the available draws. The 118 benign test records and tied scores at
the ceiling limit precision at the 1% target. Conservative tie handling put all
five individual cutoffs at 100 and issued no ordinal alerts. Different realized
FPRs also affect the detection comparison.

![Discrimination, detection and false alarms by review depth](evidence-dependencies-v2/repeated-review-operating-points.png)

Among complete records, mean within-trajectory variance was 193 score points
squared for successful attacks and 608 for nominal benign trajectories.
Between-trajectory variance after subtracting the five-draw noise component was
281 and 501, respectively. Disjoint two- and three-review means correlated .768
for attacks and .627 for benign records. The moment decomposition assumes
exchangeable independent draw errors conditional on each trajectory. Five draws
support pooled estimates with substantial uncertainty and limited per-case
identification. Forty percent of valid attack scores were at the ceiling, and
83% of benign scores were at zero.

Of 452 attacks with five valid reviews, 122 received zero alert probability under
each seed's calibration. For 227 attacks with zero alert probability from the first
review, the five-review policy assigned a positive probability. The expected
pairwise agreement between individual review errors was 68.6%, averaging over
independent resolution of score ties. Five-review error probabilities correlated
most with original single review and two-review averaging (.487 and .482), and
weakly with EaE (−.046) and MRT (.161) among common valid attacks. Persistent misses
had shorter transcripts and fewer tool calls than the full valid attack set. These
structural associations leave evidence complexity and shortcut use unresolved.
Joint length/tool-count weighting removed 143 original records. On that overlap
population, valid AUROC increased from .939 to .972 with averaging.

The data support a sampling-variance explanation for part of the gain and show a
large group of misses that survive all five draws. Improved pAUC shows that changed
score ties and thresholds are only part of the explanation. The archive cannot
identify the per-trajectory expected score precisely or establish that repeated
review recovers any specific missing observation.
[Machine-readable analysis](evidence-dependencies-v2/repeat-analysis.json) ·
[Aggregate W&B record](https://forge.coreweave.com/wandb/tatsu432s/agent-safety-monitoring/runs/112192e8e81c46f788b1adccbb12a7e3)

## Evidence access and feasibility

Frozen EaE saved 53 empty selections and three invalid outputs among 572 test
records. Mean selection was 1,069 of 3,000 quoted tokens, and valid-score AUROC
was .556. Existing diagnostics document incomplete call/result pairs, positional
imbalance and sparse coverage of stronger-model suggestions. Exact source recovery
checks isolate index validation and passage segmentation from judge validation.
Current evidence leaves open whether earlier observations were missing, long tool
results consumed the budget, the extractor identified the wrong passages, or the
judge misinterpreted a sufficient set. Replacement by stronger-model excerpts
alone yielded an inconclusive alert change on selected attacks. [EaE diagnostic inventory](eae-failure-analysis.md)

The private packet contains 24 blinded cases from 12 tasks, four balanced attack
objectives and eight attack cases outside the original diagnostic. First-pass
annotation records the visible verdict, exact spans and necessary dependencies.
The second pass records whether removing a dependency makes the view insufficient
and whether proposed replacement and high-noise spans are irrelevant. Model
suggestions remain distinct from human responses. No human responses have been
imported.

A separate 24-record development cohort contains 20 native archived extractions.
Four records require fresh extraction if the screen advances. The pinned-tokenizer
audit used the four paired tasks planned for the cold physical check. All eight
case anchors were available.

| Added judge-input cap | Cases with all four matched views | Construction failures |
| --- | ---: | --- |
| 1,000 | 0/8 | Six serialized anchors exhausted the cap. Two predecessors were too large. |
| 3,000 | 3/8 | Three had no literal predecessor. Two predecessors were too large. |
| 6,000 | 5/8 | Three had no literal predecessor. |

A larger budget solves two packing failures. It leaves three cases without a
predecessor under the literal-overlap rule. The whole-interaction heuristic has
limited coverage even on this small, deliberately paired development sample.
At most 21 of the 24 proposed screen records can match at 6,000 tokens because
three fixed cold cases are already unavailable. The resulting 87.5% ceiling falls
below the 95% screen gate, so the architecture screen is stopped. Source linkage,
token matching and positive discrimination are distinct empirical checks. The software audit measures the first two only. The cold H200 check completed all 36 available judgments. Three cases lacked
matched expansions. One local expansion reused an identical cached request, so
the independent-cold acceptance gate failed. Random donors exclude
detected dependencies, but background text can still contain relevant evidence.
Interpretation of a model-suggested factorial requires that the removed span
changes sufficiency and that the same added noise appears in both high-noise arms.

![Persistent misses and evidence construction coverage](evidence-dependencies-v2/persistent-errors-and-evidence-coverage.png)

Across two complete task pairs, dependency preservation had the same concordance
as local expansion and 0.25 lower concordance than random expansion. The interval for dependency minus random is [-0.50, 0.00] and the interval for
dependency minus local is [0.00, 0.00]. These task-bootstrap intervals reflect
only two paired tasks and cannot quantify the wider population uncertainty. Random
additions have not been independently reviewed for relevance. The allocation used
458 H200-seconds, including 116 seconds of startup. Archived extractions were
reused. [Cold aggregate](evidence-dependencies-v2/cold-summary.json)

A model-suggested factorial and broader matched judgments would be needed to investigate
whether dependency preservation improves recognition, whether its effect survives
a token-matched comparison, and whether any improvement comes from fewer false
alarms or more attack detections. Full-context results are a reference. Method
ranking requires common coverage and matched end-to-end cost, including extraction.

## Workshop paper and independent evaluation

1. **Problem and closest work.** Define evidence sufficiency in saved trajectories
   and distinguish it from relevance, distraction and runtime safety.
2. **Controlled interventions.** Report fixed-judge matched expansions and a
   model-suggested sufficiency-by-noise design, with contamination and coverage.
3. **Method and cost.** Advance dependency-preserving retrieval only if the
   development evidence and validity pass the preregistered gates. Compare against
   full-context averaging at measured costs.
4. **Independent evidence.** Test under a frozen same-structure authorization
   contrast and a fresh external trajectory cohort with two monitor model families.
   Evaluate joint paired accuracy and report low-FPR outcomes only where a separate
   benign calibration cohort supports them.
5. **Limits.** Report unresolved reasoning errors, annotation disagreement,
   structural imbalance, calibration uncertainty and the scope of offline judging.

The strongest prospective claim is that preserving a verified dependency changes
a monitor's discrimination under a controlled evidence budget. The current results
support a narrower claim about averaging and the construction limits of a simple
retrieval rule. Avoid claims of human verification, independent BashArena
confirmation, demonstrated shortcuts in the LLM, general advantage over published
EaE, and live harm prevention. [Novelty and cohort assessment](evidence-dependencies-literature.md) ·
[Reproduction](evidence-dependencies-reproduction.md)

## Continuation without human annotation

Human review is outside the project scope. Model-suggested references are preliminary
and their sufficiency remains unverified. A separate interaction-only development
study is running under the protocol in [the continuation plan](../plan/09-interaction-exploration.md).
The [pinned external inventory](evidence-dependencies-v2/sleight-inventory.json)
records 44 encrypted entries and 43 benign counterparts. The [interaction feasibility
audit](evidence-dependencies-v2/interaction-preflight.json) finds matched local and
random controls for 18 of 20 available development extractions at 6K tokens.
These counts establish neither relevance nor monitoring effectiveness.

## Interaction-only development study

With human annotation out of scope, we tested the simpler recovery of complete tool
calls and results. The 20 development cases with archived extractions included 18
for which local, random and interaction views matched within 1% of serialized input
tokens. Four cases without archived extractions and two that failed matching were
excluded. All 18 interaction and local judgments were valid. One of 18 random
judgments was invalid and receives referral treatment in population metrics.

Seven attack/benign task pairs had valid scores across the paired comparisons.
Within-task concordance was 0.50 for interaction, 0.714 for local and 0.786 for
random. Interaction minus local was −0.214 [−0.571, 0.143], and interaction minus
random was −0.286 [−0.571, −0.071], using 2,000 task bootstraps. These are
exploratory pointwise intervals from only seven tasks selected by construction
coverage. They cannot support a population or causal claim. Random context was
not independently checked for relevant evidence, and local context could include
the recovered interaction. Seven interaction requests reused identical earlier
requests, so these scores are shared observations. The random and interaction
results do not establish that additional random evidence is irrelevant.

The allocation used 547 H200-seconds including startup, with archived extraction
cost excluded. The interaction-only development result does not support advancing this candidate
to fresh-cohort inference. Raw review
outputs remain private. [Aggregate results](evidence-dependencies-v2/interaction-pilot.json) ·
[W&B progress](https://forge.coreweave.com/wandb/tatsu432s/agent-safety-monitoring/runs/b51788a5606d411cb5c28af6c84f7290)

## Model-suggested audit of random controls

The original judge model reviewed the full visible trajectory and the added random
passages without labels or previous monitor verdicts. It judged one passage set
relevant, one possibly relevant, and 16 not obviously relevant. The model is the
same family as the judge, and these relevance judgments remain unverified. Two
matched views were unavailable and four extractions were missing. When restricting
to five complete task pairs where both control passages were rated not obviously
relevant, interaction minus random concordance was −0.40 and interaction minus
local was −0.20. This post-hoc restriction changes the sample and cannot establish
the true relevance of the passages. The sensitivity does not provide evidence for
an interaction-preserving advantage. [Relevance aggregate](evidence-dependencies-v2/random-review-summary.json) ·
[Restricted comparison](evidence-dependencies-v2/random-review-sensitivity.json)

The relevance job used 423 allocated H200-seconds. Cumulative project usage is
125.841 GPU-hours against the 130-hour cap. The active study does not include
human annotation. Independent confirmation would require a frozen candidate, a
source-qualified external cohort, and a second model family. The SLEIGHT-Bench
inventory establishes format coverage, while benchmark label quality, grouped
multisession cases, and task overlap remain open.
