"""Configuration loaded from environment / .env."""
import os
from dataclasses import dataclass

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:  # dotenv optional at runtime
    pass


def _bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in ("1", "true", "yes", "on")


@dataclass(frozen=True)
class Settings:
    coinbase_api_key: str = os.getenv("COINBASE_API_KEY", "")
    coinbase_api_secret: str = os.getenv("COINBASE_API_SECRET", "")
    webhook_token: str = os.getenv("WEBHOOK_TOKEN", "")
    quote_currency: str = os.getenv("QUOTE_CURRENCY", "USD")
    risk_per_trade_pct: float = float(os.getenv("RISK_PER_TRADE_PCT", "1.0"))
    default_stop_pct: float = float(os.getenv("DEFAULT_STOP_PCT", "2.0"))
    default_tp_pct: float = float(os.getenv("DEFAULT_TP_PCT", "4.0"))
    # Safety first: default to dry-run so nothing trades until you opt in.
    dry_run: bool = _bool(os.getenv("DRY_RUN"), True)


settings = Settings()
