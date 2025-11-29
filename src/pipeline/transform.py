"""Transformations, scoring, and recommendations for product performance."""
from __future__ import annotations

from typing import Dict, List, Tuple

import numpy as np
import pandas as pd

from .data_models import ProductMetrics


MIN_VOLUME_DEFAULTS: Dict[str, float] = {
    "impressions": 50,
    "sessions": 20,
    "clicks": 10,
}


def merge_ads_ga4(
    ads_df: pd.DataFrame, ga4_df: pd.DataFrame, join_key: str = "product_id"
) -> pd.DataFrame:
    return ads_df.merge(ga4_df, on=join_key, how="outer", suffixes=("_ads", "_ga4"))


def compute_metrics(row: pd.Series) -> ProductMetrics:
    impressions = int(row.get("impressions", 0) or 0)
    clicks = int(row.get("clicks", 0) or 0)
    cost = float(row.get("cost", 0.0) or 0.0)
    conversions = float(row.get("conversions", 0.0) or 0.0)
    conversion_value = float(row.get("conversion_value", 0.0) or 0.0)
    sessions = int(row.get("sessions", 0) or 0)
    add_to_cart = int(row.get("addToCarts", 0) or row.get("add_to_cart", 0) or 0)
    begin_checkout = int(
        row.get("beginCheckout", 0) or row.get("begin_checkout", 0) or 0
    )
    purchases = int(row.get("purchases", 0) or 0)

    ctr = clicks / impressions if impressions else 0.0
    cpc = cost / clicks if clicks else 0.0
    roas = conversion_value / cost if cost else 0.0
    add_to_cart_rate = add_to_cart / sessions if sessions else 0.0
    checkout_rate = begin_checkout / add_to_cart if add_to_cart else 0.0
    purchase_rate = purchases / sessions if sessions else 0.0
    aov = conversion_value / purchases if purchases else 0.0

    return ProductMetrics(
        product_id=row.get("product_id", "unknown"),
        impressions=impressions,
        clicks=clicks,
        cost=cost,
        conversions=conversions,
        conversion_value=conversion_value,
        sessions=sessions,
        add_to_cart=add_to_cart,
        begin_checkout=begin_checkout,
        purchases=purchases,
        ctr=ctr,
        cpc=cpc,
        roas=roas,
        add_to_cart_rate=add_to_cart_rate,
        checkout_rate=checkout_rate,
        purchase_rate=purchase_rate,
        aov=aov,
    )


def apply_volume_filter(
    df: pd.DataFrame, thresholds: Dict[str, float] = MIN_VOLUME_DEFAULTS
) -> pd.DataFrame:
    mask = np.ones(len(df), dtype=bool)
    for key, minimum in thresholds.items():
        if key in df.columns:
            mask &= df[key].fillna(0) >= minimum
    return df[mask].copy()


def percentile_scores(series: pd.Series) -> pd.Series:
    return series.rank(pct=True, method="max").fillna(0)


def score_products(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["attention_score"] = percentile_scores(df["impressions"])
    df["effectiveness_score"] = percentile_scores(df["roas"])
    df["priority"] = df["attention_score"] - df["effectiveness_score"]
    return df


def flag_rules(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    flags: List[Dict[str, str]] = []
    for _, row in df.iterrows():
        product_flags: Dict[str, str] = {}
        if row["attention_score"] >= 0.7 and row["effectiveness_score"] <= 0.3:
            product_flags["attention_vs_effectiveness"] = "High attention, low effectiveness"
        if row["impressions"] >= df["impressions"].quantile(0.8) and row["ctr"] <= df["ctr"].quantile(0.3):
            product_flags["ctr_drop"] = "High impressions but low CTR"
        if row.get("add_to_cart", 0) >= df.get("add_to_cart", pd.Series()).quantile(0.7) and row.get("checkout_rate", 0) <= df.get("checkout_rate", pd.Series()).quantile(0.3):
            product_flags["cart_to_checkout"] = "Strong add-to-cart, weak checkout or purchase"
        flags.append(product_flags)
    df["flags"] = flags
    return df


LABELS = {
    "scale": "Scale",
    "optimize": "Optimize ads/landing page",
    "pause": "Pause",
    "maintain": "Maintain",
}


def recommendation_for_row(row: pd.Series) -> Tuple[str, str]:
    if row["effectiveness_score"] >= 0.8 and row["attention_score"] >= 0.5:
        return LABELS["scale"], "Increase budget and expand reach."
    if row["priority"] > 0.2:
        return LABELS["optimize"], "Refine creatives/landing page to improve efficiency."
    if row["effectiveness_score"] < 0.2 and row["impressions"] < df_impressions_soft_cap(row):
        return LABELS["pause"], "Pause or reduce spend until fundamentals improve."
    return LABELS["maintain"], "Maintain current settings and monitor."


def df_impressions_soft_cap(row: pd.Series) -> float:
    return max(100.0, row["impressions"] * 0.5)


def attach_recommendations(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    labels = []
    recs = []
    for _, row in df.iterrows():
        label, rec = recommendation_for_row(row)
        labels.append(label)
        recs.append(rec)
    df["label"] = labels
    df["recommendation"] = recs
    return df


def transform_pipeline(
    ads_df: pd.DataFrame,
    ga4_df: pd.DataFrame,
    volume_thresholds: Dict[str, float] = MIN_VOLUME_DEFAULTS,
) -> pd.DataFrame:
    merged = merge_ads_ga4(ads_df, ga4_df)
    metrics = pd.DataFrame([compute_metrics(row).to_dict() for _, row in merged.iterrows()])
    metrics = apply_volume_filter(metrics, thresholds=volume_thresholds)
    metrics = score_products(metrics)
    metrics = flag_rules(metrics)
    metrics = attach_recommendations(metrics)
    metrics = metrics.sort_values("priority", ascending=False)
    return metrics.reset_index(drop=True)
