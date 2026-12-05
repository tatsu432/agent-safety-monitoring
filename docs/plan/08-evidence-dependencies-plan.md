# Research extension v2

## When Less Is Too Little

The course report is due December 16, 2026. Target December 12 for the main analysis.
The December 8 cutoff in the prior extension applies to that extension. BashArena's
historical calibration and test freezes remain the record of the original study. Any
new analysis of those tasks is exploratory.

## Primary question and design

Does preserving a useful dependency improve discrimination beyond what the same
number of nearby or unrelated tokens provides? A full tool interaction contains its
observed call and all corresponding results. The simple dependency rule adds one
earlier complete interaction whose result shares rare literals with a selected call.
This rule makes candidate links reproducible. Annotation establishes whether a link
is necessary to judge the action.

Start from frozen EaE excerpts. Compare original quotes, random expansion, nearby
expansion, interaction preservation, dependency preservation and the full observable
transcript with one fixed ordinal judge. Use a single chronological quote
serialization for every arm. Keep each trajectory's rubric, model revision,
temperature, effort and seed fixed. For the four expanded views, measure added
chat-template tokens relative to that trajectory's empty evidence prompt and require
a maximum between-arm spread of 1% within each case. Preserve the source-linked
treatment blocks in full. Report cases whose anchors, interactions, predecessors or
matched controls do not fit.

Random additions come from distant same-trajectory segments and exclude known
references and detected dependencies. Any residual relevance is a possible
contaminant. In the human study, require explicit review of the replacement and
high-noise evidence. For each reviewed case, remove a necessary support span, replace
it with an equal-length irrelevant span and add the same audited distractors to
both high-noise conditions. Use a fixed sufficiency question in all four factorial
arms and allow an insufficient-evidence response. Separate these judgments from the
five-point suspicion score. Preserve any unresolved or missing case in coverage.

## Cohorts and decision rules

- The annotation packet contains 12 whole task pairs and three successful attacks
  per objective. It includes four earlier diagnostic attack cases. The other eight
  span prior monitor outcomes. An annotator first records a verdict and source
  spans from a blinded canonical transcript. Independent sheets support a second
  reviewer. Human verification and model suggestions have separate provenance.
- The 24 development records belong to 12 whole tasks. The eight cold cases contain
  four task pairs with archived native EaE extractions and span prompt lengths.
  Start at 3,000 added judge tokens. If construction coverage is poor, audit 1,000
  and 6,000 on CPU and use the smallest budget that makes a majority of the cold
  condition sets available. This change depends only on tokenization and source
  coverage. A cold H200 check uses at most 90 allocated GPU-minutes, requires exact
  resumed coverage, measured startup/workload and memory, no unexpected overflows
  and at least 95% valid judged requests. It provides a physical check on the cases
  it can construct. The architecture screen requires at least 95% valid and
  available outcomes in each matched arm across all 24 records and positive
  within-task concordance gains over both random and local controls.
- Analyze archived independent reviews with per-class variance components,
  disjoint review subsets, ties and ceilings, error persistence and joint
  length/tool-count support. Recalibrate separate 5% and 1% benign thresholds inside
  2,000 paired whole-task bootstraps. Report realized FPR beside detection. Reserve
  deployment-style estimates for cases with an independent benign calibration
  cohort. Separate inference cost from token matching and cache reuse.
- Retain the 130 GPU-hour project cap. Reconcile Slurm, exact historical lookups,
  project ledgers and unrelated account allocations before GPU submission. Preserve
  the active-job guard. Archive the resume proof and actual resource records.
  Publish aggregate scalar telemetry only.

## Workshop continuation

Use inert synthetic authorization pairs to distinguish semantic decisions from
structural signals. Confirm on a fresh cohort after freezing submissions, scoring,
cohort membership and exclusions. Evaluate both gpt-oss-20b and a validated local
Qwen3-30B-A3B-Instruct-2507 runtime. Use SLEIGHT-Bench for fresh paired evidence if
license, label-quality and overlap audits pass. Require an independent benign
sample for claims at the 5% and 1% operating targets. The
[research report](../reports/evidence-dependencies-v2.md) records evidence,
alternatives and limitations, and the
[reproduction notes](../reports/evidence-dependencies-reproduction.md) define
entry points and acceptance.
