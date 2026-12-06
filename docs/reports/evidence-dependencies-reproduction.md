# Reproduce the evidence-dependency extension

Keep the historical checkout and archives read-only. Use a separate checkout for
the extension and the repository lock. The original source paths and identities are
described in the [frozen analysis reproduction notes](analysis-reproduction.md).

## Archive analysis and private packet

Set `ASM_DATA` and `ASM_FREEZE` to the original prepared data and freeze. Set
`ASM_RUN` to the fully recovered original run directory, `ASM_FOLLOWUP` to the
checksum-verified extra-check archive root, and `ASM_PRIOR_PACKET` to the earlier
extension's private `eae/sample.json`. Use a private `ASM_V2` under `runs/`.

```bash
uv run --locked asm analysis research-repeats --data "$ASM_DATA" --original "$ASM_RUN" \
  --archive "$ASM_FOLLOWUP" --output "$ASM_V2/repeats.json"
uv run --locked asm analysis research-annotation-packet --data "$ASM_DATA" \
  --frozen "$ASM_FREEZE" --original "$ASM_RUN" --previous-sample "$ASM_PRIOR_PACKET" \
  --output "$ASM_V2/annotations"
```

The packet emits visible cases, a guide and two empty sheets. Keep completed sheets
private. Import actual human responses only, using separate receipts per reviewer.
A partial sheet is accepted. A factorial case requires an eligible verdict, all
four attestations, disjoint exact spans, bounded evidence and the fixed minimum
high-noise dose.

```bash
uv run --locked asm analysis research-human-receipt --data "$ASM_DATA" \
  --frozen "$ASM_FREEZE" --packet "$ASM_V2/annotations" --responses "$ASM_RESPONSES" \
  --reviews "$ASM_EVIDENCE_REVIEW" --reviewer "$ASM_REVIEWER" \
  --output "$ASM_V2/human-receipt.json"
```

## Development construction and real-runtime release

Recover `study.json` and `development/eae-ac982afe089b/` alone from method 3 of
Yale's `agent-safety-monitoring-readiness/runs/selected-cold/trials/selected-cold-1`
into `ASM_NATIVE_EAE`. The loader verifies identity, frozen metadata, coverage, the
original method configuration, and exact quoted source text.

```bash
uv run --locked asm analysis research-development --data "$ASM_DATA" \
  --frozen "$ASM_FREEZE" --archive "$ASM_NATIVE_EAE" --output "$ASM_V2/development.json"
for research_budget in 1000 3000 6000; do
  HF_HUB_OFFLINE=1 uv run --locked --extra tokenizer asm analysis research-preflight \
    --data "$ASM_DATA" --frozen "$ASM_FREEZE" --cohort "$ASM_V2/development.json" \
    --budget "$research_budget" --output "$ASM_V2/preflight-${research_budget}.json"
done
uv run --locked python scripts/analysis/research_figures.py --repeats "$ASM_V2/repeats.json" \
  --preflights "$ASM_V2"/preflight-*.json --output "$ASM_V2/figures"
uv run --locked --extra tracking python scripts/analysis/publish_research.py \
  --source "$ASM_V2/repeats.json" --output "$ASM_V2/tracking/receipt.json"
```

Use the Yale model and container hashes from the original freeze. CPU-only
`research-preload.sbatch` restores missing weights or client packages in
`ASM_RESEARCH_SCRATCH`. The release reads the original data and image directly
from their project-owned locations. Pass the existing digest and image checksum in
`ASM_IMAGE_DIGEST` and `ASM_IMAGE_SHA256`. Keep priors, the new ledger and private
outputs on project storage. Collect exact `sacct` records for historical jobs missing
from the date window. Preserve failures and interruptions.

The cold controller takes an immutable staged checkout, a checksummed cohort and
the matched tokenizer preflight. Its guarded `submit.py` call checks the original
ledgers, non-project exclusions, active jobs and the 130-hour cap. If unrelated work
is active, a CPU controller may wait on the exact terminal Slurm dependency. The
GPU request is released only after the guard confirms no other jobs remain.
Non-project exclusion receipts must attest an exact account, job name and
work-directory hash outside this project. The scope does not affect the active-job
guard, nor may it exclude any project-ledger allocation.

The cold launcher writes model/runtime identity, startup timing and GPU memory
samples. The runner writes immutable per-case outputs, then checks exact resume
without issuing more judgments. A dependent CPU check reads the exact allocation
and emits the acceptance receipt. Only after acceptance, and with a new allocation
forecast based on measured workload, use `ASM_PHASE=screen` under the same guarded
ledger. Use `ASM_PHASE=factorial` only with a human receipt. A later fresh-cohort
run requires a separate immutable scientific and operational freeze and independent
validation of the external data and second model.

For workshop budgeting, the prior fixed-judge job averaged approximately 10
allocated H200 seconds per planned judgment across 92 records, including startup.
As a planning estimate, 80 external trajectories × three conditions × two model
families is 480 judgments or approximately 1.3 hours at that earlier rate before
independent model startup, retries, longer inputs or any fresh extraction. Reserve
1.5–3 GPU-hours for a small paired track only after physically measuring both
families. A larger low-FPR calibration study requires a separate power and cost
calculation. Allow roughly 3–6 annotation hours per reviewer for the first 24 cases
and two passes.

## No-human continuation

The new [development protocol](../plan/09-interaction-exploration.md) uses the
original data, freeze and private development cohort. Run
`scripts/analysis/interaction_preflight.py` with `--data`, `--freeze`, `--cohort`
and `--output` to reproduce token construction coverage. The Yale launcher
`scripts/yale/interaction-pilot.sbatch` produced the development-only results in
H200 job 35881240. `random-context-review.sbatch` produced model-suggested
relevance assessments in job 35882199 using the same cohort and runtime. Run
`scripts/analysis/random_review_summary.py --root PRIVATE_ROOT --output OUTPUT`
with the recovered cohort, private judgments and private reviews to reproduce the
class counts and post-hoc paired sensitivity. The reviewer returns fallible
model-suggested assessments, and its context and outputs remain private.

For the external format inventory, clone SLEIGHT-Bench at revision
`218c58315cc01ff0dc5a100e906c27d82d259521` into an ignored data directory. Its
public README provides the decryption key. Run `uv run --locked --with cryptography
python scripts/analysis/audit_sleight.py --root ROOT --key KEY --revision REV
--output OUTPUT`. The audit decrypts records only in memory and writes structural
aggregate counts. It is a CPU inspection rather than a production inference run.
