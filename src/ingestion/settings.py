"""Small configuration helpers; secrets stay in the ignored .env file."""

import json
import os
from datetime import datetime
from pathlib import Path

import psycopg
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]


def project_path(value):
    path = Path(value)
    return path if path.is_absolute() else PROJECT_ROOT / path


def load_environment():
    load_dotenv(PROJECT_ROOT / ".env")


def connect_database(role="extractor"):
    load_environment()
    prefixes = {"owner": "POSTGRES", "writer": "WRITER", "extractor": "EXTRACTOR"}
    prefix = prefixes[role]
    # No fallback to the owner when extractor credentials are missing.
    return psycopg.connect(
        host=os.environ["POSTGRES_HOST"],
        port=os.environ["POSTGRES_PORT"],
        dbname=os.environ["POSTGRES_DB"],
        user=os.environ[f"{prefix}_USER"],
        password=os.environ[f"{prefix}_PASSWORD"],
        connect_timeout=5,
        autocommit=True,
    )


def aware_time(value):
    parsed = datetime.fromisoformat(value)
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError("Timestamp must include a timezone")
    return parsed


def replay_settings(path="config/phase1.json"):
    settings = json.loads(project_path(path).read_text(encoding="utf-8"))
    if settings["chunk_size"] <= 0:
        raise ValueError("chunk_size must be positive")
    aware_time(settings["published_at"])
    return settings
