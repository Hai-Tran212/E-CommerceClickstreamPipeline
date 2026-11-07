"""Extract one SQL source to Bronze. Run only after replay batches commit."""

import argparse

from src.ingestion.postgres import extract_postgres
from src.ingestion.settings import connect_database, project_path, replay_settings


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", choices=("transactions", "customers"))
    parser.add_argument("--config", default="config/phase1.json")
    parser.add_argument("--run-id", required=True)
    parser.add_argument(
        "--window-end", required=True, help="ISO timestamp including timezone"
    )
    parser.add_argument("--page-size", type=int, default=2)
    parser.add_argument("--bronze-root", default="data/bronze")
    parser.add_argument("--state-root", default="data/checkpoints")
    parser.add_argument("--fail-at", choices=("before_manifest", "after_manifest"))
    args = parser.parse_args()
    settings = replay_settings(args.config)
    with connect_database("extractor") as conn:
        report = extract_postgres(
            conn,
            args.source,
            settings["dataset_version"],
            settings[args.source]["logical_filename"],
            args.window_end,
            args.page_size,
            project_path(args.bronze_root),
            project_path(args.state_root),
            args.run_id,
            args.fail_at,
        )
    print("Completed SQL window:", report["row_count"], "rows; source:", args.source)


if __name__ == "__main__":
    main()
