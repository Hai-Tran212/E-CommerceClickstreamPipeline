"""Select a bounded real CSV sample and its matching snapshots without Spark."""

import argparse
import csv
from collections import Counter
from datetime import UTC, datetime
from decimal import Decimal, localcontext
from itertools import islice

from scripts.phase1.checksum_practice import file_sha256
from src.ingestion.bronze import atomic_json
from src.ingestion.settings import project_path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rows", type=int, default=1000)
    args = parser.parse_args()
    if not 1 <= args.rows <= 10000:
        raise ValueError("This bounded smoke test supports 1 to 10000 transactions")
    raw = project_path("data/raw")
    root = project_path(f"data/real_sample/head-{args.rows}-v1")
    if root.exists():
        raise ValueError(
            "Sample directory already exists; reuse its saved config/evidence"
        )
    with (raw / "transactions_train.csv").open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        fields = reader.fieldnames
        transactions = list(islice(reader, args.rows))
    if len(transactions) != args.rows:
        raise ValueError("Real source has fewer rows than requested")

    # Compute a small independent oracle from raw strings, never from Spark output.
    # A failed expectation stays visible; rows are not cleaned to make the run pass.
    with localcontext() as context:
        context.prec = 50
        total = Decimal(0)
        for row in transactions:
            parsed_date = datetime.strptime(row["t_dat"], "%Y-%m-%d").date()
            price = Decimal(row["price"])
            if (
                parsed_date.isoformat() != row["t_dat"]
                or not price.is_finite()
                or price < 0
                or price != price.quantize(Decimal("1e-21"))
                or price >= Decimal(10000000)
                or not row["article_id"].strip()
                or row["sales_channel_id"] not in ("1", "2")
            ):
                raise ValueError(
                    "Sample has an unexpected business defect; investigate before publication"
                )
            total += price
    root.mkdir(parents=True)
    with (root / "transactions.csv").open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(transactions)

    counts = {"transactions": len(transactions)}
    missing = {}
    for source, key in (("customers", "customer_id"), ("articles", "article_id")):
        requested = {row[key] for row in transactions}
        found = set()
        # Stream the real lookup CSV once, keeping only referenced records.
        with (
            (raw / f"{source}.csv").open(encoding="utf-8", newline="") as stream,
            (root / f"{source}.csv").open("x", encoding="utf-8", newline="") as output,
        ):
            reader = csv.DictReader(stream)
            writer = csv.DictWriter(output, fieldnames=reader.fieldnames)
            writer.writeheader()
            for row in reader:
                identity = row[key]
                if identity in requested:
                    if identity in found:
                        raise ValueError(
                            f"Duplicate referenced key in real {source} snapshot"
                        )
                    writer.writerow(row)
                    found.add(identity)
        counts[source] = len(found)
        missing[source] = len(requested - found)

    relative = root.relative_to(project_path(".")).as_posix()
    version = f"hm-head-{args.rows}-v1"
    published = "2026-11-10T01:00:00+00:00"
    replay = {
        "dataset_version": version,
        "batch_id": "real-sample-001",
        "published_at": published,
        "chunk_size": 100,
        **{
            source: {
                "csv": f"{relative}/{source}.csv",
                "logical_filename": f"{source}.csv",
                "manifest": f"{relative}/source_manifests/{source}.json",
            }
            for source in ("transactions", "customers")
        },
    }
    workflow = {
        "environment": "real-sample",
        "run_id": "real-sample-001",
        "source_version": version,
        "catalog_version": file_sha256(root / "articles.csv"),
        "window_end": published,
        "page_size": 100,
        "expected_rows": counts,
        "output_root": f"{relative}/output",
        "catalog_base_url": "http://catalog_api:8000",
    }
    business_tuples = Counter(
        tuple(row[name] for name in fields) for row in transactions
    )
    provenance = {
        "created_at": datetime.now(UTC).isoformat(),
        "selection": f"First {args.rows} parsed transactions, original zero-based row positions 0..{args.rows - 1}",
        "sample_version": version,
        "counts": counts,
        "missing_lookup_keys": missing,
        "business_date_start": min(row["t_dat"] for row in transactions),
        "business_date_end": max(row["t_dat"] for row in transactions),
        "expected_accepted_rows": len(transactions),
        "expected_quarantine_rows": 0,
        "expected_sales_value": str(total),
        "repeated_business_value_occurrences": sum(
            n - 1 for n in business_tuples.values()
        ),
        "source_files": [
            {"name": name, "bytes": (raw / name).stat().st_size}
            for name in ("transactions_train.csv", "customers.csv", "articles.csv")
        ],
        "sample_sha256": {name: file_sha256(root / f"{name}.csv") for name in counts},
        "scope": "Prefix smoke test with matching real lookups; not random, full-data, source-freshness or performance evidence. Original transaction bytes not fully hashed.",
    }
    atomic_json(root / "replay.json", replay)
    atomic_json(root / "workflow.json", workflow)
    atomic_json(root / "sample.json", provenance)
    print(
        "Real sample prepared:",
        counts,
        "date range:",
        provenance["business_date_start"],
        provenance["business_date_end"],
    )
    print("Expected exact value:", str(total), "; input/config/evidence:", relative)


if __name__ == "__main__":
    main()
