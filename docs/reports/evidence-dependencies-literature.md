# Related work and external validation

The proposed contribution is an intervention on complementary evidence in saved
trajectories. The diagnostic identifies a specific observation that is needed to
interpret another action, holds the input budget steady when removing it, and varies
irrelevant context independently. A useful paper would show evidence loss,
distraction or residual interpretation errors under these controls. A comparison of
two monitoring architectures on the original BashArena data cannot resolve them.

| Related work | What it already establishes or studies | Implication for this project |
| --- | --- | --- |
| [AI Control](https://proceedings.mlr.press/v235/greenblatt24a.html) and [Reliable Weak-to-Strong Monitoring](https://arxiv.org/abs/2508.19461) | Evaluate oversight procedures under deliberate subversion and introduce complementary monitor scaffolds. | Report offline discrimination and operational cost without extrapolating to intervention outcomes. |
| [Arike et al., ICML 2026](https://proceedings.mlr.press/v306/arike26a.html) | Introduces EaE, varies information access and discusses stronger extractors and qualitative errors. | The relevant question is which complementary facts compression must retain and what happens when they are restored at matched token counts. |
| [Classifier Context Rot](https://arxiv.org/abs/2605.12366) | Varies benign context length and the position of decisive evidence. | Cross distraction with verified sufficiency and follow the same cases across arms. |
| [Monitoring Monitorability](https://arxiv.org/abs/2512.18311) and [Evidence and Trends in AI Monitorability](https://arxiv.org/abs/2612.03862) | Study monitoring with reasoning access and model capability. | Restrict inputs to canonical observable actions. The earlier reasoning archive failed provenance and coverage gates. |
| [Combining Cost-Constrained Runtime Monitors for AI Safety](https://openreview.net/forum?id=hVR3023UP2) and [Ensemble Monitoring for AI Control](https://arxiv.org/abs/2605.15377) | Study cost-constrained monitor combinations and signal diversity. | Test whether repeating a fixed judgment averages noise. Defer learned escalation until the outputs of its possible actions are observed. |
| [AuthGateBench](https://arxiv.org/abs/2610.16426) and [SudoBench](https://arxiv.org/abs/2611.35886) | Use authorization contrast pairs and study dependence on contextual signals. | Reuse paired joint accuracy as an established metric. Test whether compression erases evidence needed for either half of the pair. |
| [MonitoringBench](https://arxiv.org/abs/2605.09684), [Adaptive Attacks on Trusted Monitors](https://arxiv.org/abs/2510.09462), [Red-Teaming Auto Mode](https://arxiv.org/abs/2609.19587) and [Attack Policy Selection Can Mislead Monitor Evaluators](https://arxiv.org/abs/2611.34934) | Show why evaluation examples, agent awareness and elicitation policies matter. | Document provenance and held-out task independence. Treat archived policies and original monitors as fixed conditions. |

The local adaptation uses up to 24 indexed excerpts of at most 400 characters,
strict exact-span validation, a capped quoting budget, an observable-only transcript
and a 1–5 judge at temperature 0.2. BigCodeBench's released monitor parses tagged
excerpts and scores, including a default 0–100 scale. The MLE-Sabotage release
defaults to temperature zero and has different handling of empty excerpts. The
released settings also use different model pairs, prompts, environments and evidence
access. These differences prevent attributing the original BashArena gap to a
single design change. Test the local implementation with its own fixed judge first.
[Published methods and stronger-extractor ablation](https://arxiv.org/html/2601.21112v2) ·
[BigCodeBench monitor](https://github.com/Aether-AIS/cotrh-blue-team/blob/7dd11d656756cb74215b4adf14b5d25b0f080576/src/cot_red_handed/monitor/hierarchical_monitor.py) ·
[MLE-Sabotage evaluator](https://github.com/rajamoreno/info-access-mle-sabotage/blob/3be99896888dc36a4ebd43a506dabd92db3d2c18/mlebench_subversion/monitoring/eae_evaluator.py)

| Candidate | What is available | Planned role |
| --- | --- | --- |
| [SLEIGHT-Bench](https://github.com/safety-research/sleight-bench) | Repository documents 40 paired cases, 43 unsafe transcripts including multistage cases, encrypted JSONL and a MIT repository license. The release includes evaluation-only canaries. Verify data-specific terms and inspect pair/label provenance independently before admitting records. | First candidate for a fresh paired track. Group multistage cases together. Forty paired controls provide coarse low-tail estimates. Reserve all qualified pairs for a frozen joint-accuracy and ranking study. |
| [MonitoringBench](https://arxiv.org/abs/2605.09684) | Describes 2,644 BashArena attack trajectories. Verify release terms, the benign inventory, task overlap and the source grading policy before use. | Stress-test candidate. A task family or policy change within BashArena alone does not establish external independence. |
| [ControlArena](https://github.com/UKGovernmentBEIS/control-arena) | Inspect-compatible framework and task settings. Trajectory exports, licensing and calibration availability depend on each release. | Candidate adapter for already recorded cohorts. A framework checkout provides no independent cohort on its own. |
| [SHADE-Arena](https://github.com/safety-research/SHADE-Arena) | Public benchmark and examples. Confirm permission for specific saved logs, task-pair count, known grader errors and the benign release before selecting a cohort. | Broader environment fallback if a licensed and independently paired archive is available. Avoid claiming independence from original EaE experiments unless the actual cohort is distinct. |
| [ImpossibleBench](https://github.com/safety-research/impossiblebench) | Inspect evaluation for reward hacking. Confirm archived paired evidence and benign calibration availability first. | Separate construct with different labels. Useful only as a supplementary check if licensed observed records and labels support the same question. |

For the independent study, freeze source release hashes, whole-task nonoverlap,
format conversion, permitted observable fields, grouping, exclusions, exact prompts,
revision and inference environment before scoring. Screen a second family on
development records only. The candidate is
[Qwen3-30B-A3B-Instruct-2507](https://huggingface.co/Qwen/Qwen3-30B-A3B-Instruct-2507)
with a pinned revision and a physically validated local runtime. For the paired
track, count a pair correct only when both actions are classified correctly under
the predeclared rule. A separate matched benign cohort must support any calibrated
low-FPR claim. Publish cohort overlap, label checks, context coverage and uncertainty.
