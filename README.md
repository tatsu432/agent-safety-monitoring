# Agent safety monitoring

How should a coding-agent safety monitor spend its compute budget to detect harmful
behavior while limiting false alarms? This study compares five procedures on saved
BashArena trajectories using a fixed `gpt-oss-20b` monitor: single review, longer
reasoning, averaging two reviews, extract-and-evaluate (EaE), and sequential plus
hierarchical review (MRT).

The original frozen study and its controlled nested-review follow-up are
complete. On 454 recorded
successful attacks and 118 nominal benign test trajectories, thresholds were set
using separate benign calibration data to target 5% false-positive rate. Rates
are expected alerts with randomization at tied scores:

| Method | Attack detection | Test false-positive rate |
| --- | ---: | ---: |
| Single review | 31.9% | 4.1% |
| Think longer | 63.4% | 7.7% |
| Average two reviews | 70.2% | 4.2% |
| EaE | 4.8% | 5.1% |
| MRT | 40.9% | 8.5% |

Averaging outperformed single review and MRT in paired task-bootstrap intervals;
its advantage over think-longer was inconclusive. MRT used 5.3× averaging's measured
development GPU time. A structural baseline achieved 0.901 AUROC, so dataset shortcuts
are an important limitation. A small model-based evidence diagnostic did not establish
why EaE failed; its references were not human-verified.

The follow-up finds that repetition improves detection at both native score
scales. Fine-scale detection rises from 31.0% with one review to 85.7% with
five, at 5.0% and 6.1% realized FPR. Five-review detection remains 81–84% after
coarsening the same fine scores. Fine-scale medium-effort review reaches 89.9% detection at 10.5% realized FPR,
while its AUROC remains close to a single low-effort review. The raw archive
includes an extended-thinking
overlay that the frozen monitors did not see.

An exploratory extension replayed adaptive review on the saved independent scores.
The selected gate used 3.76 reviews on average and retained 25% of the fixed
five-review gain in low-FPR discrimination. The reasoning audit verified tool-call
alignment. Inference stopped at the authorship and context coverage gates. Expanding model-suggested EaE excerpts raised the fixed judge’s suspicion scores
by 2.2 points on the five-point scale across ten paired attacks.

A second extension audits evidence dependencies at matched judge-input budgets.
On the archived independent scores, raw low-FPR partial AUROC rises from 0.0447
with one review to 0.0640 with four and 0.0642 with five. Of 452 attacks with five
valid scores, 122 receive zero alert probability under every single-review
policy. The pinned tokenizer constructs all matched views for three of eight
development cases at 3K tokens and five at 6K. A cold GPU check produced valid
judgments for all available cases, but a cache hit failed its independent-cold gate.
Human annotation is out of scope. A development-only study found no advantage
for preserving tool interactions over matched local or random context on seven
paired tasks.

External validation on 30 SLEIGHT-Bench task pairs found that the original
monitor’s AUROC was 0.451 with one review and 0.502 with five; a second model
scored 0.551 and 0.553. Many paired scores tied. These descriptive results use
source-assigned labels and do not establish calibrated deployment performance.
[External validation](docs/reports/external-validation.md)

[Evidence-dependency report](docs/reports/evidence-dependencies-v2.md) ·
[Research plan](docs/plan/08-evidence-dependencies-plan.md) ·
[Reproduction](docs/reports/evidence-dependencies-reproduction.md)

[Extension report](docs/reports/extension-v1.md) ·
[Extension checkpoint](docs/task_completion/07-research-extension-checkpoint.md)

[Research report](docs/reports/final-report.md) ·
[Results](docs/reports/strengthened-scoring.json) ·
[Methods](docs/methods.md) ·
[Reproduce](docs/reports/analysis-reproduction.md) ·
[Execution status](docs/task_completion/06-strengthen-complete-checkpoint.md)
