"""Call the Catalog API over HTTP and publish JSONL Bronze evidence."""

import argparse
import os

import httpx

from src.ingestion.catalog import extract_catalog
from src.ingestion.catalog_client import CatalogClient
from src.ingestion.settings import load_environment, project_path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--page-size", type=int, default=2)
    parser.add_argument("--bronze-root", default="data/bronze")
    args = parser.parse_args()
    load_environment()
    with httpx.Client(
        base_url=os.environ.get("CATALOG_BASE_URL", "http://127.0.0.1:8000"),
        timeout=httpx.Timeout(10.0, connect=3.0),
        follow_redirects=False,
    ) as http:
        client = CatalogClient(
            http, project_path("data/errors") / args.run_id, args.run_id
        )
        report = extract_catalog(
            client, args.page_size, project_path(args.bronze_root), args.run_id
        )
    print("Completed catalog:", report["row_count"], "articles")


if __name__ == "__main__":
    main()
