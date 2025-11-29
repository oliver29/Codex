"""Data fetchers for Google Ads and GA4."""
from __future__ import annotations

from datetime import datetime, timedelta
from typing import Iterable, Optional

import pandas as pd


DATE_FMT = "%Y-%m-%d"


class FetchWindow:
    """Helper to generate start and end dates for fetchers."""

    def __init__(self, days_back: int = 30):
        self.days_back = days_back

    def bounds(self) -> tuple[str, str]:
        end_date = datetime.utcnow().date()
        start_date = end_date - timedelta(days=self.days_back)
        return start_date.strftime(DATE_FMT), end_date.strftime(DATE_FMT)


def fetch_google_ads_performance(
    client,
    customer_id: str,
    sku_field: str,
    resource_name: str = "customer",
    days_back: int = 30,
) -> pd.DataFrame:
    """Fetch Google Ads performance aggregated by SKU.

    The function expects an initialized Google Ads API client and returns a
    dataframe with at least `product_id`, `impressions`, `clicks`, `cost`,
    `conversions`, and `conversion_value`.
    """

    from google.ads.googleads.client import GoogleAdsClient  # type: ignore

    if not isinstance(client, GoogleAdsClient):
        raise TypeError("client must be an instance of GoogleAdsClient")

    start_date, end_date = FetchWindow(days_back).bounds()
    ga_service = client.get_service("GoogleAdsService")

    query = f"""
        SELECT
          segments.date,
          metrics.impressions,
          metrics.clicks,
          metrics.cost_micros,
          metrics.conversions,
          metrics.conversions_value,
          {resource_name}.{sku_field} AS product_id
        FROM {resource_name}_product_group_view
        WHERE segments.date BETWEEN '{start_date}' AND '{end_date}'
    """

    results = ga_service.search(customer_id=customer_id, query=query)
    rows = []
    for row in results:
        rows.append(
            {
                "product_id": getattr(row, resource_name).value,
                "impressions": row.metrics.impressions,
                "clicks": row.metrics.clicks,
                "cost": row.metrics.cost_micros / 1_000_000,
                "conversions": row.metrics.conversions,
                "conversion_value": row.metrics.conversions_value,
            }
        )

    return pd.DataFrame(rows)


def fetch_ga4_events(
    property_id: str,
    credentials,
    sku_dimension: str = "item_id",
    days_back: int = 30,
    metrics: Optional[Iterable[str]] = None,
) -> pd.DataFrame:
    """Fetch GA4 e-commerce events aggregated by SKU."""

    from google.analytics.data_v1beta import BetaAnalyticsDataClient  # type: ignore
    from google.analytics.data_v1beta.types import DateRange, Dimension, Metric, RunReportRequest  # type: ignore

    metrics = metrics or [
        "sessions",
        "addToCarts",
        "beginCheckout",
        "purchases",
    ]

    client = BetaAnalyticsDataClient(credentials=credentials)
    start_date, end_date = FetchWindow(days_back).bounds()

    request = RunReportRequest(
        property=f"properties/{property_id}",
        dimensions=[Dimension(name=sku_dimension)],
        metrics=[Metric(name=name) for name in metrics],
        date_ranges=[DateRange(start_date=start_date, end_date=end_date)],
    )
    response = client.run_report(request)

    rows = []
    for row in response.rows:
        record = {"product_id": row.dimension_values[0].value}
        for metric_header, metric_value in zip(
            response.metric_headers, row.metric_values
        ):
            record[metric_header.name] = float(metric_value.value)
        rows.append(record)

    return pd.DataFrame(rows)
