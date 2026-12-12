"""Create an isolated arrival-gate failure while retaining a trusted publication."""

import hashlib
import json
from pathlib import Path

from src.ingestion.bronze import atomic_json, load_json
from src.orchestration.settings import read_settings
from src.orchestration.workflow import run_workflow


def main():
    settings = read_settings("config/phase4_sample.json").model_copy(
        update={
            "environment": "phase5-report-demo",
            "run_id": "blocked-arrival-demo",
            "expected_rows": {"transactions": 3, "customers": 3, "articles": 4},
        }
    )
    status_path = (
        settings.root / "workflow" / settings.run_id / "attempt-0001" / "status.json"
    )
    if status_path.exists():
        raise ValueError(
            "Experiment already exists; keep its evidence rather than overwriting it"
        )
    trusted = load_json(Path("data/phase4/lab/publication.json"))
    pointer = settings.root / "publication.json"
    atomic_json(pointer, trusted)
    before = hashlib.sha256(pointer.read_bytes()).hexdigest()
    try:
        run_workflow(settings)
    except ValueError as error:
        if "Incomplete articles" not in str(error):
            raise
    else:
        raise AssertionError(
            "An expected count of four must reject the three-article snapshot"
        )
    status = load_json(status_path)
    assert status["failed_task"] == "input_gate"
    assert status["tasks"]["publish"] == "BLOCKED"
    assert hashlib.sha256(pointer.read_bytes()).hexdigest() == before
    assert not (status_path.parent.parent / "completion.json").exists()
    atomic_json(
        settings.root / "report_failure_evidence.json",
        {
            "status": "PASSED",
            "experiment": "Controlled incorrect arrival expectation",
            "expected_articles": 4,
            "actual_articles": 3,
            "failed_task": "input_gate",
            "latest_attempt": str(status_path),
            "trusted_publication_unchanged": True,
            "trusted_run": trusted["run_id"],
            "trusted_rows": trusted["totals"]["rows"],
            "trusted_value": trusted["totals"]["value"],
            "scope": "Isolated environment with a copy of the existing trusted pointer; main lab state untouched",
        },
    )
    print(json.dumps({"status": "PASSED", "latest_attempt": str(status_path)}))


if __name__ == "__main__":
    main()
