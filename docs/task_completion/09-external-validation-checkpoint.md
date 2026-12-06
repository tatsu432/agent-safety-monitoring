# External validation checkpoint

The human-annotation component is out of scope by user direction. The completed
BashArena analyses and interaction-only development screen are documented in the
[evidence-dependency report](../reports/evidence-dependencies-v2.md); the latter did
not meet its promotion criterion. We therefore evaluated the frozen original
full-context monitor, rather than claiming a validated dependency-preserving method.

The external cohort, filtering, model protocols, comparisons, aggregate outcomes,
resource usage and limitations are documented in the [external validation
report](../reports/external-validation.md). The [validation plan](../plan/10-external-validation.md)
records the design, including the separately constructed authorization contrasts.
Raw trajectories, model responses and per-case identifiers remain in private project
storage. Public artifacts contain aggregate statistics and reproducible analysis code.

The external sample has no separate benign calibration set; its ROC quantities are
descriptive. The source labels and automated checks do not prove actual harm. These
results do not establish a live safety benefit, LLM reliance on shortcuts, or the
sufficiency of model-selected evidence. The independent calibrated evaluation and
larger cohort described in the report remain future research, rather than completed
claims.

The two-model external cohort and the two-model constructed authorization probe
finished with complete verified review inventories. The latter contains eight
synthetic scenarios per model and does not substitute for independent evidence
verification. Cumulative Slurm-accounted project usage was 127.942 GPU-hours
against the 130-hour cap. The validation suite passed 141 tests.
