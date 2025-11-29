"""Output helpers for exporting results to files and Slack."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Iterable, Optional

import pandas as pd
import requests


def write_csv(df: pd.DataFrame, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False)
    return path


def post_to_slack(df: pd.DataFrame, webhook_url: str, top_n: int = 10) -> None:
    payload = {
        "text": "Top products by priority",
        "blocks": [
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": "*Top products by priority*",
                },
            },
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": format_slack_table(df.head(top_n)),
                },
            },
        ],
    }
    response = requests.post(webhook_url, data=json.dumps(payload), headers={"Content-Type": "application/json"})
    response.raise_for_status()


def format_slack_table(df: pd.DataFrame, columns: Optional[Iterable[str]] = None) -> str:
    columns = columns or ["product_id", "priority", "label", "roas", "ctr", "sessions", "add_to_cart", "purchases"]
    selected = df[columns]
    rows = [" | ".join(columns), " | ".join("---" for _ in columns)]
    for _, row in selected.iterrows():
        rows.append(" | ".join(str(row[col]) for col in columns))
    return "\n".join(rows)
