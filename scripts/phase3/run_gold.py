"""Build an immutable complete Gold star from one completed Silver release."""

import argparse
import json
from pathlib import Path

from src.gold.pipeline import run_phase3
from src.ingestion.bronze import load_json
from src.silver.runtime import local_session


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("config/phase3.json"))
    parser.add_argument("--output-root", type=Path, default=Path("data/phase3"))
    parser.add_argument("--run-id", required=True)
    args = parser.parse_args()
    spark = local_session()
    try:
        release = run_phase3(
            spark, load_json(args.config), args.output_root, args.run_id
        )
        print(json.dumps(release["report"], ensure_ascii=False, indent=2))
    finally:
        spark.stop()


if __name__ == "__main__":
    main()
