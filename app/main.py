"""FastAPI webhook receiver.

TradingView alert -> POST /webhook -> token check -> Executor -> Coinbase.
Run locally:  uvicorn app.main:app --host 0.0.0.0 --port 8000
Expose it:    cloudflared tunnel --url http://localhost:8000
"""
import logging

from fastapi import FastAPI, HTTPException
from pydantic import ValidationError

from .config import settings
from .models import Alert
from .executor import Executor

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s %(message)s")
log = logging.getLogger("webhook")

app = FastAPI(title="TradingView → Coinbase Webhook", version="0.1.0")
executor = Executor()


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "dry_run": settings.dry_run}


@app.post("/webhook")
async def webhook(payload: dict) -> dict:
    # Validate against the alert schema.
    try:
        alert = Alert(**payload)
    except ValidationError as e:
        raise HTTPException(status_code=422, detail=e.errors())

    # Shared-secret auth (constant-time-ish check).
    if not settings.webhook_token or alert.token != settings.webhook_token:
        raise HTTPException(status_code=401, detail="bad token")

    log.info("alert: action=%s symbol=%s tf=%s price=%s",
             alert.action, alert.symbol, alert.timeframe, alert.price)
    result = executor.handle(alert)
    return result
