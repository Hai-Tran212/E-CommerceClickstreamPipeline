"""Run from ecommerce/: python -m scripts.phase2.run_silver --help."""

import argparse
import json
from pathlib import Path

from src.ingestion.bronze import load_json
from src.silver.pipeline import run_phase2
from src.silver.runtime import local_session


def main():
    parser = argparse.ArgumentParser(
        description="Build a complete scoped Silver release"
    )
    parser.add_argument("--config", type=Path, default=Path("config/phase2.json"))
    parser.add_argument("--output-root", type=Path, default=Path("data/phase2"))
    parser.add_argument("--run-id", required=True)
    args = parser.parse_args()
    spark = local_session()
    try:
        result = run_phase2(
            spark, load_json(args.config), args.output_root, args.run_id
        )
        print(json.dumps(result["report"], indent=2, ensure_ascii=False))
    finally:
        spark.stop()


if __name__ == "__main__":
    main()
