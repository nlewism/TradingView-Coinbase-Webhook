"""Turns an Alert into Coinbase orders.

Flow:
  buy   -> size the trade, market-buy entry, then place a TP (limit) and SL (stop-limit).
  sell  -> same as close for spot (you can't short spot): flatten the base position.
  close -> cancel resting orders and market-sell the held base balance.

OCO caveat: Coinbase has no native OCO/bracket, so once the TP or SL fills you must
cancel the sibling order. A production build runs a small watcher (WebSocket user
channel or a poll loop) to do that — see `reconcile_oco` below (left as a TODO).
"""
from __future__ import annotations
import logging

from .config import settings
from .models import Alert
from .risk import build_plan
from .coinbase_client import CoinbaseClient

log = logging.getLogger("executor")


class Executor:
    def __init__(self, client: CoinbaseClient | None = None) -> None:
        self.client = client or CoinbaseClient()
        # Tracks resting bracket legs per product so we can cancel on close.
        self._open_orders: dict[str, list[str]] = {}

    def handle(self, alert: Alert) -> dict:
        action = alert.action
        if action == "buy":
            return self._open_long(alert)
        if action in ("sell", "close"):
            return self._flatten(alert)
        return {"status": "ignored", "reason": f"unknown action {action!r}"}

    def _open_long(self, alert: Alert) -> dict:
        product_id = alert.product_id()
        entry = alert.price or self.client.get_price(product_id)
        if entry <= 0:
            return {"status": "error", "reason": "no entry price (alert.price missing and market lookup failed)"}

        quote_equity = self.client.get_available_quote(settings.quote_currency)
        plan = build_plan(alert, entry, quote_equity)
        if plan.base_size <= 0:
            return {"status": "error", "reason": "computed size is zero — check balance/risk settings"}

        entry_res = self.client.market_buy(product_id, plan.quote_size)
        sl_res = self.client.stop_limit_sell(
            product_id, plan.base_size,
            stop_price=round(plan.stop, 2),
            limit_price=round(plan.stop * 0.999, 2),  # small buffer below the stop trigger
        )
        tp_res = self.client.limit_sell(product_id, plan.base_size, limit_price=round(plan.take_profit, 2))

        return {
            "status": "ok",
            "action": "buy",
            "plan": plan.__dict__,
            "orders": {"entry": entry_res, "stop_loss": sl_res, "take_profit": tp_res},
            "note": "TODO: start an OCO watcher to cancel the sibling leg when TP or SL fills.",
        }

    def _flatten(self, alert: Alert) -> dict:
        product_id = alert.product_id()
        # TODO: cancel this product's resting bracket legs first (track real order ids).
        position = self.client.get_base_position(product_id)
        if position <= 0:
            return {"status": "noop", "reason": "no base position to close"}
        res = self.client.market_sell(product_id, position)
        return {"status": "ok", "action": alert.action, "closed_size": position, "order": res}

    def reconcile_oco(self) -> None:
        """TODO: watch order fills (WebSocket user channel or poll) and, when one
        bracket leg fills, cancel the other. This is what makes TP/SL behave as OCO."""
        raise NotImplementedError
