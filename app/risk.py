"""Position sizing and stop-loss / take-profit derivation.

This is the layer that REPLACES TradingView's unreliable native stop losses:
you compute the levels here and enforce them with real Coinbase orders.
"""
from __future__ import annotations
from dataclasses import dataclass
from typing import Optional

from .config import settings
from .models import Alert


@dataclass
class TradePlan:
    product_id: str
    entry: float
    stop: float
    take_profit: float
    base_size: float
    quote_size: float


def derive_levels(entry: float, alert: Alert) -> tuple[float, float]:
    """Return (stop, take_profit) absolute prices for a LONG entry.

    Uses explicit levels from the alert when present, else the % defaults.
    (Spot only supports longs — see README. Extend here for shorts/perps.)
    """
    stop = alert.stop_loss if alert.stop_loss is not None \
        else entry * (1 - settings.default_stop_pct / 100)
    tp = alert.take_profit if alert.take_profit is not None \
        else entry * (1 + settings.default_tp_pct / 100)
    return stop, tp


def size_by_risk(quote_equity: float, entry: float, stop: float, risk_pct: float) -> float:
    """Base-asset size such that (entry - stop) loss ≈ risk_pct of quote equity.

    Caps the notional at the available quote balance (no leverage on spot).
    """
    per_unit_risk = abs(entry - stop)
    if per_unit_risk <= 0 or entry <= 0:
        return 0.0
    risk_amount = quote_equity * (risk_pct / 100)
    size = risk_amount / per_unit_risk
    max_affordable = quote_equity / entry
    return max(0.0, min(size, max_affordable))


def build_plan(alert: Alert, entry: float, quote_equity: float) -> TradePlan:
    stop, tp = derive_levels(entry, alert)
    risk_pct = alert.risk_pct if alert.risk_pct is not None else settings.risk_per_trade_pct
    base_size = alert.size if alert.size is not None else size_by_risk(quote_equity, entry, stop, risk_pct)
    return TradePlan(
        product_id=alert.product_id(),
        entry=entry,
        stop=stop,
        take_profit=tp,
        base_size=round(base_size, 8),
        quote_size=round(base_size * entry, 2),
    )
