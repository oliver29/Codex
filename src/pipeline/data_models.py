"""Data models for advertising and analytics product metrics."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, Optional


@dataclass
class ProductSignals:
    """Raw signals for a single product."""

    product_id: str
    impressions: int = 0
    clicks: int = 0
    cost: float = 0.0
    conversions: float = 0.0
    conversion_value: float = 0.0
    sessions: int = 0
    add_to_cart: int = 0
    begin_checkout: int = 0
    purchases: int = 0

    def to_dict(self) -> Dict[str, float]:
        return {
            "product_id": self.product_id,
            "impressions": self.impressions,
            "clicks": self.clicks,
            "cost": self.cost,
            "conversions": self.conversions,
            "conversion_value": self.conversion_value,
            "sessions": self.sessions,
            "add_to_cart": self.add_to_cart,
            "begin_checkout": self.begin_checkout,
            "purchases": self.purchases,
        }


@dataclass
class ProductMetrics(ProductSignals):
    """Derived metrics for effectiveness and prioritization."""

    ctr: float = 0.0
    cpc: float = 0.0
    roas: float = 0.0
    add_to_cart_rate: float = 0.0
    checkout_rate: float = 0.0
    purchase_rate: float = 0.0
    aov: float = 0.0
    attention_score: Optional[float] = None
    effectiveness_score: Optional[float] = None
    priority: Optional[float] = None
    flags: Dict[str, str] = field(default_factory=dict)
    recommendation: Optional[str] = None

    def to_dict(self) -> Dict[str, float]:
        base = super().to_dict()
        base.update(
            {
                "ctr": self.ctr,
                "cpc": self.cpc,
                "roas": self.roas,
                "add_to_cart_rate": self.add_to_cart_rate,
                "checkout_rate": self.checkout_rate,
                "purchase_rate": self.purchase_rate,
                "aov": self.aov,
                "attention_score": self.attention_score,
                "effectiveness_score": self.effectiveness_score,
                "priority": self.priority,
                "flags": ", ".join(f"{k}:{v}" for k, v in self.flags.items())
                if self.flags
                else "",
                "recommendation": self.recommendation or "",
            }
        )
        return base
