import runpy
from pathlib import Path

import pytest

from agent_safety_monitoring.io import digest

SUBMIT = runpy.run_path(Path(__file__).parents[1] / "scripts/yale/submit.py")
EXCLUDE = SUBMIT["exclude_unrelated_jobs"]

RECORDS = (
    "JobID|State|ElapsedRaw|AllocTRES|Comment\n1|COMPLETED|60|gres/gpu=1|\n2|TIMEOUT|60|gres/gpu=1|"
)


def test_scoped_cap_checks_exact_terminal_nonproject_job():
    receipt = {"2": {"job_name": "ood-jupyter", "work_dir_sha256": digest("/course/homework")}}
    query = lambda argv: "2|ood-jupyter|researcher|course|TIMEOUT|/course/homework"  # noqa: E731
    scoped = EXCLUDE(RECORDS, receipt, [{"job_id": 1}], query, user="researcher", account="course")
    assert scoped == RECORDS.rsplit("\n", 1)[0]


@pytest.mark.parametrize(
    "status,folder", [("RUNNING", "/course/hw"), ("FAILED", "/agent-safety-monitoring")]
)
def test_exclusion_rejects_active_or_project_work(status, folder):
    receipt = {"2": {"job_name": "notebook", "work_dir_sha256": digest(folder)}}
    query = lambda argv: f"2|notebook|researcher|course|{status}|{folder}"  # noqa: E731
    with pytest.raises(ValueError, match="active, project-associated"):
        EXCLUDE(RECORDS, receipt, [], query, user="researcher", account="course")


def test_active_job_guard_retains_other_jobs():
    assert SUBMIT["active_jobs"](
        "42\n43",
        True,
        {
            "SLURM_JOB_ID": "42",
            "SLURM_JOB_NAME": "asm-review-controller",
        },
    ) == ["43"]
