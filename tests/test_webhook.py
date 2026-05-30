"""Smoke test — runs entirely in DRY_RUN, no Coinbase calls, no keys needed.

    pip install fastapi uvicorn pydantic httpx pytest
    DRY_RUN=true WEBHOOK_TOKEN=test pytest -q
"""
import os
os.environ.setdefault("DRY_RUN", "true")
os.environ.setdefault("WEBHOOK_TOKEN", "test")

from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["dry_run"] is True


def test_rejects_bad_token():
    r = client.post("/webhook", json={"token": "wrong", "action": "buy", "symbol": "BTC-USD"})
    assert r.status_code == 401


def test_buy_dry_run_builds_bracket():
    payload = {"token": "test", "action": "buy", "symbol": "BTCUSD",
               "timeframe": "1H", "price": 50000, "stop_loss": 49000, "take_profit": 52000}
    r = client.post("/webhook", json=payload)
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["plan"]["product_id"] == "BTC-USD"
    assert body["orders"]["stop_loss"]["dry_run"] is True
