"""CLI entrypoint for the product attention/effectiveness pipeline."""
from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from .transform import MIN_VOLUME_DEFAULTS, transform_pipeline
from .outputs import post_to_slack, write_csv


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run product priority scoring.")
    parser.add_argument("ads_data", type=Path, help="CSV file with Google Ads metrics (must include product_id).")
    parser.add_argument("ga4_data", type=Path, help="CSV file with GA4 metrics (must include product_id).")
    parser.add_argument("--output", type=Path, default=Path("artifacts/prioritized_products.csv"), help="Where to write the output CSV.")
    parser.add_argument("--slack-webhook", type=str, default=None, help="Slack webhook URL to post the top products.")
    parser.add_argument("--volume-thresholds", type=str, default=None, help="Comma-separated thresholds, e.g. impressions=100,clicks=20,sessions=50")
    return parser.parse_args()


def parse_thresholds(raw: str | None) -> dict[str, float]:
    if not raw:
        return MIN_VOLUME_DEFAULTS
    thresholds: dict[str, float] = {}
    for pair in raw.split(","):
        key, value = pair.split("=")
        thresholds[key.strip()] = float(value)
    return {**MIN_VOLUME_DEFAULTS, **thresholds}


def load_csv(path: Path) -> pd.DataFrame:
    return pd.read_csv(path)


def main() -> None:
    args = parse_args()
    volume_thresholds = parse_thresholds(args.volume_thresholds)

    ads_df = load_csv(args.ads_data)
    ga4_df = load_csv(args.ga4_data)
    metrics = transform_pipeline(ads_df, ga4_df, volume_thresholds=volume_thresholds)

    output_path = write_csv(metrics, args.output)
    print(f"Wrote prioritized products to {output_path}")

    if args.slack_webhook:
        post_to_slack(metrics, args.slack_webhook)
        print("Posted summary to Slack")


if __name__ == "__main__":
    main()
