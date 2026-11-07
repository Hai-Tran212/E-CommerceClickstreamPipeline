"""Explicitly register immutable input bytes; never bless a changed registration."""

import argparse
import json

from scripts.phase1.checksum_practice import file_sha256
from src.ingestion.settings import project_path, replay_settings


def register_source(csv_path, manifest_path, version, filename):
    expected = {
        "dataset_version": version,
        "logical_filename": filename,
        "checksum_algorithm": "sha256",
        "sha256": file_sha256(csv_path),
    }
    if manifest_path.exists():
        stored = json.loads(manifest_path.read_text(encoding="utf-8"))
        if stored != expected:
            raise ValueError("Registration differs: investigate or use a new version")
        return
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    with manifest_path.open("x", encoding="utf-8") as file:
        json.dump(expected, file, indent=2)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="config/phase1.json")
    args = parser.parse_args()
    settings = replay_settings(args.config)
    for source in ("transactions", "customers"):
        entry = settings[source]
        register_source(
            project_path(entry["csv"]),
            project_path(entry["manifest"]),
            settings["dataset_version"],
            entry["logical_filename"],
        )
        print("Registered:", source, settings["dataset_version"])


if __name__ == "__main__":
    main()
