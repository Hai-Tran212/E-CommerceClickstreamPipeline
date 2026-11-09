"""Pinned Silver input -> isolated Gold attempt -> controls -> completion record."""

import platform
from datetime import UTC, datetime
from pathlib import Path, PureWindowsPath

from scripts.phase1.checksum_practice import file_sha256
from src.gold.controls import reconcile, validate_fact_references
from src.gold.model import build_gold, validate_dimensions
from src.ingestion.bronze import atomic_json, load_json, start_attempt
from src.silver.runtime import configure_session
from src.silver.storage import write_tables

REQUIRED_TABLES = ("sales", "articles", "customers")


def silver_input(completion_path):
    path = Path(completion_path).resolve()
    release = load_json(path)
    if (
        release.get("status") != "COMPLETED"
        or release.get("scope") != "complete_selected_windows"
        or release.get("input_plan", {}).get("contract") != "phase2-v1"
    ):
        raise ValueError("Select a completed phase2-v1 Silver release")
    references = {}
    for name in REQUIRED_TABLES:
        reference = release["tables"][name]
        version = reference["version"]
        if type(version) is not int or version < 0:
            raise ValueError("Silver must pin a nonnegative Delta version")
        # Resolve only attempt/table descendants of this completion. This also
        # supports moving the whole release tree between Windows and Linux.
        parts = PureWindowsPath(reference["path"]).parts
        if (
            len(parts) < 2
            or not parts[-2].startswith("attempt-")
            or parts[-1] != name
            or ".." in parts
        ):
            raise ValueError("Silver table reference must belong to its release")
        references[name] = {
            "path": str(path.parent.joinpath(*parts[-2:])),
            "version": version,
        }
    return release, {
        "contract": "phase3-v1",
        "key_lifecycle": "complete_star_rebuild",
        "silver_completion": str(path),
        "silver_completion_sha256": file_sha256(path),
        "silver_run_id": release["run_id"],
        "silver_input_plan": release["input_plan"],
        "tables": references,
    }


def read_table(spark, reference):
    return (
        spark.read.format("delta")
        .option("versionAsOf", reference["version"])
        .load(reference["path"])
    )


def publish_gold(spark, sales, tables, attempt, plan, report):
    """Audit before raising; table writes and readback precede the only publication."""
    audit_path = attempt / "reconciliation.json"
    audit = reconcile(sales, tables["fact_sales_transactions"], plan)
    atomic_json(audit_path, audit)
    if audit["status"] != "PASSED":
        raise ValueError("Publication blocked: Silver/Gold reconciliation failed")
    report["dimensions"] = validate_dimensions(tables)
    report["references"] = validate_fact_references(
        tables["fact_sales_transactions"], tables
    )
    versions = write_tables(tables, attempt)
    written = {
        name: read_table(spark, reference) for name, reference in versions.items()
    }
    audit = reconcile(sales, written["fact_sales_transactions"], plan)
    atomic_json(audit_path, audit)
    if audit["status"] != "PASSED":
        raise ValueError("Publication blocked: persisted Gold reconciliation failed")
    validate_dimensions(written)
    validate_fact_references(written["fact_sales_transactions"], written)
    report["reconciliation"] = audit
    report["runtime"] = {
        "spark": spark.version,
        "python": platform.python_version(),
        "master": spark.sparkContext.master,
        "timezone": spark.conf.get("spark.sql.session.timeZone"),
    }
    atomic_json(attempt / "quality.json", report)
    result = {
        "status": "COMPLETED",
        "scope": "complete_selected_silver_release",
        "run_id": attempt.parent.name,
        "input_plan": plan,
        "tables": versions,
        "report": report,
    }
    atomic_json(attempt.parent / "completion.json", result)
    return result


def run_phase3(spark, config, output_root, run_id):
    configure_session(spark)
    _, plan = silver_input(config["silver_completion"])
    attempt, _ = start_attempt(output_root, "gold", run_id, plan)
    completion = attempt.parent / "completion.json"
    if completion.exists():
        return load_json(completion)
    cached = []
    try:
        inputs = {
            name: read_table(spark, reference).persist()
            for name, reference in plan["tables"].items()
        }
        cached.extend(inputs.values())
        tables, report = build_gold(
            inputs["sales"], inputs["articles"], inputs["customers"]
        )
        tables = {name: frame.persist() for name, frame in tables.items()}
        cached.extend(tables.values())
        return publish_gold(spark, inputs["sales"], tables, attempt, plan, report)
    except Exception as error:
        atomic_json(
            attempt / "failure.json",
            {
                "status": "FAILED",
                "run_id": run_id,
                "scope": plan,
                "checked_at": datetime.now(UTC).isoformat(),
                "error_type": type(error).__name__,
                "error": str(error),
            },
        )
        raise
    finally:
        for frame in cached:
            frame.unpersist()
