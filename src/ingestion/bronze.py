"""Local completion protocol: verified files -> manifest -> checkpoint."""

import json
import os
import re
from datetime import UTC, datetime
from pathlib import Path, PureWindowsPath

import pyarrow as pa
import pyarrow.parquet as pq

from scripts.phase1.checksum_practice import file_sha256


def atomic_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp")
    with temporary.open("w", encoding="utf-8") as file:
        json.dump(value, file, indent=2, ensure_ascii=False)
        file.flush()
        os.fsync(file.fileno())
    temporary.replace(path)


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def valid_name(value):
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,100}", value):
        raise ValueError(
            "Use 1-100 letters, numbers, underscores or hyphens for run/source IDs"
        )
    return value


def start_attempt(root, source, run_id, plan):
    run_root = Path(root) / valid_name(source) / valid_name(run_id)
    run_root.mkdir(parents=True, exist_ok=True)
    plan_path = run_root / "run.json"
    if plan_path.exists():
        if load_json(plan_path) != plan:
            raise ValueError(
                "Run settings changed; use the original settings or a new run ID"
            )
    else:
        atomic_json(plan_path, plan)
    attempt = 1
    while (run_root / f"attempt-{attempt:04d}").exists():
        attempt += 1
    directory = run_root / f"attempt-{attempt:04d}"
    directory.mkdir()
    return directory, attempt


def lineage(row, run_id, source, source_file, record_id, version):
    return {
        **row,
        "_run_id": run_id,
        "_ingested_at": datetime.now(UTC).isoformat(),
        "_source": source,
        "_source_file": source_file,
        "_source_record_id": record_id,
        "_source_version": version,
        "_schema_version": "1",
    }


def write_batch(
    attempt_dir,
    number,
    rows,
    metadata,
    file_format,
    raw_response=None,
    fail_before_manifest=False,
):
    staging = attempt_dir / f"batch-{number:06d}.incomplete"
    staging.mkdir()
    part = staging / f"part-000.{file_format}"
    if file_format == "parquet":
        pq.write_table(pa.Table.from_pylist(rows), part)
        written = pq.read_table(part).to_pylist()
    elif file_format == "jsonl":
        with part.open("w", encoding="utf-8", newline="\n") as file:
            for row in rows:
                file.write(json.dumps(row, ensure_ascii=False) + "\n")
        written = [
            json.loads(line) for line in part.read_text(encoding="utf-8").splitlines()
        ]
    else:
        raise ValueError("Unsupported Bronze format")
    if written != rows:
        raise ValueError("Bronze read-back differs from source page")
    files = [part]
    if raw_response is not None:
        raw_path = staging / "response.json"
        atomic_json(raw_path, raw_response)
        if load_json(raw_path) != raw_response:
            raise ValueError("Raw API response read-back differs")
        files.append(raw_path)
    details = [
        {"path": path.name, "sha256": file_sha256(path), "bytes": path.stat().st_size}
        for path in files
    ]
    manifest = {
        **metadata,
        "status": "COMPLETED",
        "scope": "page",
        "schema_version": "1",
        "row_count": len(written),
        "files": details,
        "completed_at": datetime.now(UTC).isoformat(),
    }
    if fail_before_manifest:
        raise RuntimeError("Injected crash before manifest")
    ready = attempt_dir / f"batch-{number:06d}"
    staging.rename(ready)
    atomic_json(ready / "manifest.json", manifest)
    return ready / "manifest.json"


def verify_manifest(path):
    manifest = load_json(path)
    if manifest.get("status") != "COMPLETED" or manifest.get("scope") != "page":
        raise ValueError("Only completed page manifests are consumable")
    count = None
    for item in manifest["files"]:
        name = item["path"]
        if Path(name).name != name:
            raise ValueError("Manifest must reference a local filename")
        target = path.parent / name
        if (
            file_sha256(target) != item["sha256"]
            or target.stat().st_size != item["bytes"]
        ):
            raise ValueError("Bronze evidence checksum/size mismatch")
        if name.endswith(".parquet"):
            count = pq.read_metadata(target).num_rows
        elif name.endswith(".jsonl"):
            count = sum(
                1 for line in target.read_text(encoding="utf-8").splitlines() if line
            )
    if count != manifest["row_count"]:
        raise ValueError("Bronze row count mismatch")
    return manifest


def completed_manifests(root):
    # Completed pages can include retry deliveries; this is not proof of a whole window.
    for path in sorted(Path(root).glob("*/*/attempt-*/batch-*/manifest.json")):
        if path.parent.name.endswith(".incomplete"):
            continue
        verify_manifest(path)
        yield path


def verify_window(path):
    summary = load_json(path)
    if summary.get("status") != "COMPLETED" or summary.get("scope") != "window":
        raise ValueError("Window is not complete")
    cursor = summary["cursor_before"]
    total = 0
    for name in summary["manifests"]:
        # Completion records can be transported from Windows to a Linux mount.
        # Interpret both slash spellings while retaining the containment check.
        relative = Path(*PureWindowsPath(name).parts)
        target = (path.parent / relative).resolve()
        if not target.is_relative_to(path.parent.resolve()):
            raise ValueError("Window manifest references an external path")
        manifest = verify_manifest(target)
        if (
            manifest["cursor_before"] != cursor
            or manifest["run_id"] != summary["run_id"]
            or manifest["source_version"] != summary["source_version"]
        ):
            raise ValueError("Window page chain differs from its completion record")
        cursor = manifest["cursor_after"]
        total += manifest["row_count"]
    if cursor != summary["cursor_after"] or total != summary["row_count"]:
        raise ValueError("Window count/cursor mismatch")
    return summary


def completed_windows(root):
    """Silver can use these verified window records instead of globbing raw parts."""
    for path in sorted(Path(root).glob("*/*/completion.json")):
        verify_window(path)
        yield path


def finish_window(run_root, plan, final_cursor):
    """Follow completed pages from the original lower boundary; ignore retry copies."""
    manifests = []
    for path in sorted(run_root.glob("attempt-*/batch-*/manifest.json")):
        if not path.parent.name.endswith(".incomplete"):
            manifests.append((path, verify_manifest(path)))
    cursor = plan["cursor_before"]
    selected = []
    total = 0
    while cursor != final_cursor:
        match = next(
            (
                (path, value)
                for path, value in manifests
                if value["cursor_before"] == cursor and value["cursor_after"] != cursor
            ),
            None,
        )
        if match is None:
            raise ValueError("Completed page chain has a gap")
        path, value = match
        selected.append(str(path.relative_to(run_root)))
        total += value["row_count"]
        cursor = value["cursor_after"]
        if len(selected) > len(manifests):
            raise ValueError("Completed page chain has a cycle")
    # An empty catalog still has one successful raw HTTP response as evidence.
    if not selected:
        for path, value in manifests:
            if (
                value["cursor_before"] == cursor == value["cursor_after"]
                and value["row_count"] == 0
            ):
                selected.append(str(path.relative_to(run_root)))
                break
    summary = {
        **plan,
        "status": "COMPLETED",
        "scope": "window",
        "cursor_after": final_cursor,
        "row_count": total,
        "manifests": selected,
    }
    target = run_root / "completion.json"
    if target.exists():
        if load_json(target) != summary:
            raise ValueError("Completed window cannot be overwritten")
    else:
        atomic_json(target, summary)
    return verify_window(target)
