# Codex product performance pipeline

This repository provides a lightweight pipeline to join Google Ads and GA4 product data, compute effectiveness/attention scores, and surface prioritized actions per SKU. The code is organized as a small Python package under `src/pipeline` with CLI entrypoints and helpers for automation.

## Features
- Fetch helpers for Google Ads and GA4 API exports keyed by `product_id` / SKU.
- Transformations that compute CTR, CPC, ROAS, add-to-cart/checkout/purchase rates, AOV, and percentile-based attention/effectiveness scores.
- Rule-based flags for high-attention–low-effectiveness, impression spikes with low CTR, and cart friction patterns.
- Recommendations and labels (Scale, Optimize ads/landing page, Pause, Maintain) sorted by priority.
- Output to CSV plus optional Slack summary posting.
- Automation helpers for scheduled runs and lightweight logging.

## Getting started
1. Install dependencies (e.g. inside a virtual environment):
   ```bash
   pip install -r requirements.txt
   ```
2. Prepare CSV extracts with at least the columns shown in `sample_data/ads_sample.csv` and `sample_data/ga4_sample.csv`.
3. Run the pipeline on the sample data:
   ```bash
   python -m src.pipeline.main sample_data/ads_sample.csv sample_data/ga4_sample.csv --output artifacts/prioritized_products.csv
   ```
   The command writes the prioritized table to `artifacts/prioritized_products.csv`.

### Slack notifications
Provide a Slack webhook to post the top products:
```bash
python -m src.pipeline.main sample_data/ads_sample.csv sample_data/ga4_sample.csv \
  --slack-webhook https://hooks.slack.com/services/XXXX/YYY/ZZZ
```

### Volume thresholds
Use `--volume-thresholds` to override defaults (impressions=50, clicks=10, sessions=20):
```bash
python -m src.pipeline.main sample_data/ads_sample.csv sample_data/ga4_sample.csv \
  --volume-thresholds impressions=200,clicks=30,sessions=80
```

## Automation
Use `src/pipeline/automation.py` inside a Cloud Run job or cron to run on a schedule. The helper exposes `default_schedule()` with a weekly expression (`0 6 * * 1`) and `run_job()` to execute the transform and post to Slack. Minimal example:
```python
from pathlib import Path
from src.pipeline.automation import run_job, log_run

result = run_job(
    ads_path=Path("/tmp/ads_latest.csv"),
    ga4_path=Path("/tmp/ga4_latest.csv"),
    output_path=Path("artifacts/prioritized_products.csv"),
    slack_webhook="https://hooks.slack.com/services/...",
)
log_run(result)
```

## API fetching
`src/pipeline/fetchers.py` includes Google Ads and GA4 fetch utilities that accept authenticated clients. Use these functions to pull the last N days of data (default 30) before passing CSV extracts into the CLI. Ensure the SKU field used in both systems matches the `product_id` column.

## Validation and monitoring
- Adjust percentile cutoffs, volume thresholds, and labels in `src/pipeline/transform.py` to tune against expert judgment.
- The `log_run` helper appends a timestamped trail of outputs to `artifacts/logs/runs.log` for drift analysis (missing products, ID mismatches, etc.).
