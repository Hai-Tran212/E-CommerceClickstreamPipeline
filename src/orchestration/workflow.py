"""A fixed sequential DAG over the existing Bronze, Silver and Gold functions."""

import json
from datetime import UTC, datetime
from pathlib import Path
from time import perf_counter

import httpx

from scripts.phase1.checksum_practice import file_sha256
from src.ingestion.bronze import atomic_json, load_json, start_attempt, verify_window
from src.ingestion.catalog import extract_catalog
from src.ingestion.catalog_client import CatalogClient
from src.ingestion.postgres import extract_postgres
from src.ingestion.settings import connect_database, project_path
from src.orchestration.gates import SOURCES, freshness, input_gate, quality_gate

# Every node requires the preceding node to succeed. Acquisition is sequential
# for this single-worker lab; input_gate requires all three completed arrivals.
TASKS = (
    "ingest_transactions",
    "ingest_customers",
    "ingest_catalog",
    "input_gate",
    "silver",
    "quality_gate",
    "gold",
    "reconcile",
    "publish",
)


def run_workflow(settings, spark=None, fail_at=None, http=None):
    root = settings.root
    bronze = root / "bronze"
    output = root / "warehouse"
    plan = {
        "contract": "phase4-v1",
        "settings": settings.model_dump(mode="json"),
        "previous_windows": [
            {"path": str(project_path(name)), "sha256": file_sha256(project_path(name))}
            for name in settings.transaction_windows
        ],
    }
    attempt, number = start_attempt(root, "workflow", settings.run_id, plan)
    completion = attempt.parent / "completion.json"
    if completion.exists():
        return load_json(completion)
    publication = (
        root / "publication.json"
        if settings.mode == "live"
        else attempt.parent / "publication.json"
    )
    statuses = dict.fromkeys(TASKS, "BLOCKED")
    active = None
    owned_spark = False

    def event(task, status, started, details=None):
        record = {
            "run_id": settings.run_id,
            "task": task,
            "attempt": number,
            "source_version": settings.source_version,
            "window_end": settings.window_end.isoformat(),
            "checked_at": datetime.now(UTC).isoformat(),
            "duration_seconds": perf_counter() - started,
            "status": status,
            **(details or {}),
        }
        with (attempt / "events.jsonl").open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(record) + "\n")
        print(json.dumps(record), flush=True)

    def task(name, action):
        nonlocal active
        active = name
        started = perf_counter()
        statuses[name] = "RUNNING"
        event(name, "RUNNING", started)
        try:
            result = action()
            if fail_at == "after_gold" and name == "gold":
                raise RuntimeError(
                    "Injected crash after Gold completion before workflow publication"
                )
        except Exception as error:
            statuses[name] = "FAILED"
            details = {"error_type": type(error).__name__}
            if name in ("input_gate", "quality_gate", "reconcile"):
                details["reason"] = str(error)
            event(name, "FAILED", started, details)
            raise
        statuses[name] = "COMPLETED"
        atomic_json(attempt / f"{name}.json", result)
        event(name, "COMPLETED", started, {"evidence": str(attempt / f"{name}.json")})
        return result

    try:
        windows = {
            source: [
                str((bronze / source / settings.run_id / "completion.json").resolve())
            ]
            for source in SOURCES
        }
        windows["transactions"] = [
            str(project_path(name).resolve()) for name in settings.transaction_windows
        ] + windows["transactions"]

        def sql_source(source):
            path = Path(windows[source][-1])
            if path.exists():
                return verify_window(path)
            state = (
                settings.state_root
                if source == "transactions"
                else settings.state_root / "snapshots" / settings.run_id
            )
            with connect_database("extractor") as conn:
                return extract_postgres(
                    conn,
                    source,
                    settings.source_version,
                    f"{source}.csv",
                    settings.window_end.isoformat(),
                    settings.page_size,
                    bronze,
                    state,
                    settings.run_id,
                    window_start=settings.window_start.isoformat()
                    if source == "transactions" and settings.window_start
                    else None,
                )

        task("ingest_transactions", lambda: sql_source("transactions"))
        task("ingest_customers", lambda: sql_source("customers"))

        def catalog():
            path = Path(windows["articles"][0])
            if path.exists():
                return verify_window(path)
            client_http = http or httpx.Client(
                base_url=settings.catalog_base_url,
                timeout=httpx.Timeout(10, connect=3),
                follow_redirects=False,
            )
            client = CatalogClient(client_http, attempt / "errors", settings.run_id)
            try:
                return extract_catalog(
                    client, settings.page_size, bronze, settings.run_id
                )
            finally:
                atomic_json(
                    attempt / "http_requests.json",
                    {
                        "requests": client.attempt_log,
                        "retry_count": sum(
                            row["status"] != 200 for row in client.attempt_log[:-1]
                        ),
                    },
                )
                if http is None:
                    client_http.close()

        task("ingest_catalog", catalog)
        inputs = task("input_gate", lambda: input_gate(settings, windows))
        # Lazy imports let acquisition/completeness checks run without Java.
        from src.gold.pipeline import run_phase3
        from src.silver.pipeline import run_phase2
        from src.silver.runtime import local_session

        def silver_task():
            nonlocal spark, owned_spark
            if spark is None:
                spark = local_session()
                owned_spark = True
            return run_phase2(spark, {"windows": windows}, output, settings.run_id)

        silver = task("silver", silver_task)
        quality = task(
            "quality_gate",
            lambda: quality_gate(silver, settings.max_quarantine_fraction),
        )
        gold = task(
            "gold",
            lambda: run_phase3(
                spark,
                {
                    "silver_completion": str(
                        output / "silver" / settings.run_id / "completion.json"
                    )
                },
                output,
                settings.run_id,
            ),
        )

        def reconciliation():
            audit = gold["report"]["reconciliation"]
            if audit["status"] != "PASSED":
                raise ValueError("Reconciliation blocks workflow publication")
            return audit

        audit = task("reconcile", reconciliation)

        def publish():
            result = {
                "status": "COMPLETED",
                "run_id": settings.run_id,
                "published_at": datetime.now(UTC).isoformat(),
                "gold_completion": str(
                    (output / "gold" / settings.run_id / "completion.json").resolve()
                ),
                "gold_completion_sha256": file_sha256(
                    output / "gold" / settings.run_id / "completion.json"
                ),
                "availability_window_end": settings.window_end.isoformat(),
                "source_version": settings.source_version,
                "totals": audit["gold"],
            }
            atomic_json(publication, result)
            return result

        published = task("publish", publish)
        result = {
            "status": "COMPLETED",
            "run_id": settings.run_id,
            "attempt": number,
            "tasks": statuses,
            "settings": settings.model_dump(mode="json"),
            "inputs": inputs,
            "quality": quality,
            "reconciliation": audit,
            "publication": published,
            "freshness": freshness(settings, publication, False),
        }
        atomic_json(attempt / "status.json", result)
        atomic_json(completion, result)
        return result
    except Exception as error:
        atomic_json(
            attempt / "status.json",
            {
                "status": "FAILED",
                "run_id": settings.run_id,
                "attempt": number,
                "failed_task": active,
                "tasks": statuses,
                "error_type": type(error).__name__,
                "freshness": freshness(settings, publication, True),
            },
        )
        raise
    finally:
        if owned_spark:
            spark.stop()
