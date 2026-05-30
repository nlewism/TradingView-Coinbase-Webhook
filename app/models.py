"""The alert contract sent by TradingView, reused from the original project.

Original payload schema (kept intentionally):
    {"token", "action", "symbol", "timeframe", "price"}

Extended with optional fields so a strategy alert can pass explicit levels.
"""
from typing import Optional, Literal
from pydantic import BaseModel


class Alert(BaseModel):
    token: str
    action: Literal["buy", "sell", "close"]
    symbol: str                      # "BTC-USD" or "BTCUSD" — normalized to a Coinbase product_id
    timeframe: Optional[str] = None
    price: Optional[float] = None    # alert price; if omitted we use the live market price

    # Optional overrides from the TradingView alert:
    stop_loss: Optional[float] = None     # absolute price
    take_profit: Optional[float] = None   # absolute price
    risk_pct: Optional[float] = None      # overrides RISK_PER_TRADE_PCT for this trade
    size: Optional[float] = None          # explicit base size, skips risk-based sizing

    def product_id(self) -> str:
        """Normalize symbol to Coinbase's 'BASE-QUOTE' product id (e.g. BTCUSD -> BTC-USD)."""
        s = self.symbol.upper().replace("/", "-")
        if "-" in s:
            return s
        for quote in ("USDC", "USDT", "USD", "EUR", "GBP", "BTC"):
            if s.endswith(quote) and len(s) > len(quote):
                return f"{s[:-len(quote)]}-{quote}"
        return s
