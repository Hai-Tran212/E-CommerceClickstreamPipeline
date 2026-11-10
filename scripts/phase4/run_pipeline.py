"""Run once now, or dispatch once at an aware timestamp using Python's scheduler."""

import argparse
import sched
import time
from datetime import UTC, datetime

from src.ingestion.settings import aware_time
from src.orchestration.settings import read_settings
from src.orchestration.workflow import run_workflow


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="config/phase4_sample.json")
    parser.add_argument(
        "--at", help="One-shot scheduled time, e.g. 2026-11-10T20:00:00+07:00"
    )
    parser.add_argument("--fail-at", choices=("after_gold",))
    args = parser.parse_args()
    settings = read_settings(args.config)
    if args.at:
        scheduled = aware_time(args.at)
        if scheduled <= datetime.now(UTC):
            raise ValueError("Scheduled time must be in the future")
        scheduler = sched.scheduler(time.time, time.sleep)
        scheduler.enterabs(
            scheduled.timestamp(),
            1,
            run_workflow,
            (settings,),
            {"fail_at": args.fail_at},
        )
        print(f"Scheduled {settings.run_id} at {scheduled.isoformat()}", flush=True)
        scheduler.run()
    else:
        run_workflow(settings, fail_at=args.fail_at)


if __name__ == "__main__":
    main()
