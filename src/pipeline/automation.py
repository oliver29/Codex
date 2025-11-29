"""Helpers for scheduling and monitoring the pipeline."""
from __future__ import annotations

import logging
from datetime import datetime
from pathlib import Path
from typing import Callable, Optional

import pandas as pd

from .main import load_csv, parse_thresholds
from .outputs import post_to_slack, write_csv
from .transform import MIN_VOLUME_DEFAULTS, transform_pipeline

logger = logging.getLogger(__name__)


def run_job(
    ads_path: Path,
    ga4_path: Path,
    output_path: Path,
    slack_webhook: Optional[str] = None,
    volume_thresholds: Optional[str] = None,
    on_complete: Optional[Callable[[pd.DataFrame], None]] = None,
) -> Path:
    """Execute the transformation and push outputs."""

    ads_df = load_csv(ads_path)
    ga4_df = load_csv(ga4_path)
    thresholds = parse_thresholds(volume_thresholds)

    logger.info("Running scoring job", extra={"ads_path": ads_path, "ga4_path": ga4_path})
    metrics = transform_pipeline(ads_df, ga4_df, volume_thresholds=thresholds)

    csv_path = write_csv(metrics, output_path)
    logger.info("Wrote CSV", extra={"path": csv_path})

    if slack_webhook:
        post_to_slack(metrics, slack_webhook)
        logger.info("Posted to Slack", extra={"webhook": "masked"})

    if on_complete:
        on_complete(metrics)

    return csv_path


def default_schedule() -> str:
    """Return a cron expression suitable for weekly runs."""

    return "0 6 * * 1"  # Mondays at 06:00 UTC


def log_run(result_path: Path, log_dir: Path = Path("artifacts/logs")) -> Path:
    log_dir.mkdir(parents=True, exist_ok=True)
    log_file = log_dir / "runs.log"
    with log_file.open("a") as handle:
        handle.write(f"{datetime.utcnow().isoformat()},{result_path}\n")
    return log_file
