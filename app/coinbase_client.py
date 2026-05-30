"""Thin wrapper around the official `coinbase-advanced-py` SDK.

Goals:
- Keep all Coinbase specifics in one place.
- Honor DRY_RUN: when on, methods log the intended action and return a fake result
  instead of hitting the API — so you can wire everything up before risking money.

NOTE: method names below follow the coinbase-advanced-py convenience helpers
(market_order_buy, limit_order_gtc_sell, stop_limit_order_gtc_sell, ...). Pin the
SDK version and confirm signatures against your installed version before going live:
https://coinbase.github.io/coinbase-advanced-py/
"""
from __future__ import annotations
import logging
import uuid
from typing import Optional

from .config import settings

log = logging.getLogger("coinbase")


class CoinbaseClient:
    def __init__(self) -> None:
        self.dry_run = settings.dry_run
        self._client = None
        if not self.dry_run:
            # Imported lazily so the app can run in DRY_RUN without the SDK installed.
            from coinbase.rest import RESTClient
            self._client = RESTClient(
                api_key=settings.coinbase_api_key,
                api_secret=settings.coinbase_api_secret,
            )

    @staticmethod
    def _coid() -> str:
        return uuid.uuid4().hex

    # ---- market data -------------------------------------------------------
    def get_price(self, product_id: str) -> float:
        if self.dry_run or self._client is None:
            log.info("[DRY_RUN] get_price(%s) -> 0.0 (provide alert.price in dry-run)", product_id)
            return 0.0
        product = self._client.get_product(product_id)
        return float(product["price"])

    def get_available_quote(self, currency: str) -> float:
        """Available balance of the quote currency (e.g. USD) for sizing."""
        if self.dry_run or self._client is None:
            log.info("[DRY_RUN] get_available_quote(%s) -> 1000.0 (stub)", currency)
            return 1000.0
        accounts = self._client.get_accounts()
        for acct in accounts["accounts"]:
            if acct["currency"] == currency:
                return float(acct["available_balance"]["value"])
        return 0.0

    def get_base_position(self, product_id: str) -> float:
        """How much of the base asset is held (used to flatten on close/sell)."""
        base = product_id.split("-")[0]
        if self.dry_run or self._client is None:
            log.info("[DRY_RUN] get_base_position(%s) -> 0.0 (stub)", product_id)
            return 0.0
        accounts = self._client.get_accounts()
        for acct in accounts["accounts"]:
            if acct["currency"] == base:
                return float(acct["available_balance"]["value"])
        return 0.0

    # ---- orders ------------------------------------------------------------
    def market_buy(self, product_id: str, quote_size: float) -> dict:
        if self.dry_run or self._client is None:
            log.info("[DRY_RUN] MARKET BUY %s for %.2f quote", product_id, quote_size)
            return {"dry_run": True, "side": "BUY", "product_id": product_id, "quote_size": quote_size}
        return self._client.market_order_buy(
            client_order_id=self._coid(), product_id=product_id, quote_size=str(quote_size)
        )

    def market_sell(self, product_id: str, base_size: float) -> dict:
        if self.dry_run or self._client is None:
            log.info("[DRY_RUN] MARKET SELL %s of %.8f base", product_id, base_size)
            return {"dry_run": True, "side": "SELL", "product_id": product_id, "base_size": base_size}
        return self._client.market_order_sell(
            client_order_id=self._coid(), product_id=product_id, base_size=str(base_size)
        )

    def limit_sell(self, product_id: str, base_size: float, limit_price: float) -> dict:
        """Take-profit leg."""
        if self.dry_run or self._client is None:
            log.info("[DRY_RUN] LIMIT SELL (TP) %s %.8f @ %.2f", product_id, base_size, limit_price)
            return {"dry_run": True, "type": "TP", "limit_price": limit_price}
        return self._client.limit_order_gtc_sell(
            client_order_id=self._coid(), product_id=product_id,
            base_size=str(base_size), limit_price=str(limit_price),
        )

    def stop_limit_sell(self, product_id: str, base_size: float,
                        stop_price: float, limit_price: float) -> dict:
        """Stop-loss leg (stop-limit). limit_price is usually a touch below stop_price."""
        if self.dry_run or self._client is None:
            log.info("[DRY_RUN] STOP-LIMIT SELL (SL) %s %.8f stop=%.2f limit=%.2f",
                     product_id, base_size, stop_price, limit_price)
            return {"dry_run": True, "type": "SL", "stop_price": stop_price, "limit_price": limit_price}
        return self._client.stop_limit_order_gtc_sell(
            client_order_id=self._coid(), product_id=product_id, base_size=str(base_size),
            limit_price=str(limit_price), stop_price=str(stop_price), stop_direction="STOP_DIRECTION_STOP_DOWN",
        )

    def cancel(self, order_ids: list[str]) -> dict:
        if self.dry_run or self._client is None:
            log.info("[DRY_RUN] CANCEL %s", order_ids)
            return {"dry_run": True, "cancelled": order_ids}
        return self._client.cancel_orders(order_ids=order_ids)
