# TradingView → Coinbase Webhook Executor

Receive TradingView strategy alerts via webhook and execute them on **Coinbase**
(Advanced Trade API), with **stop-loss / take-profit handled in Python** instead of
relying on TradingView's native (unreliable) exits.

This is a **starter skeleton**, rebuilt from an earlier MT5 version of the same idea. It
runs end-to-end in `DRY_RUN` mode (no keys, no real orders) so you can wire everything up
safely before trading.

## Architecture

```
TradingView alert  ──HTTPS POST──►  cloudflared tunnel  ──►  FastAPI /webhook (app/main.py)
                                                                  │ token auth
                                                                  ▼
                                                          Executor (app/executor.py)
                                                                  │ size + levels (app/risk.py)
                                                                  ▼
                                                          Coinbase Advanced Trade
                                                          (app/coinbase_client.py)
                                                       entry + stop-limit (SL) + limit (TP)
```

## Why the pivot fixes the old problem

The MT5 version couldn't reliably act on TradingView's stop losses. Here the alert just
says *what* happened (`buy`/`sell`/`close`); **your Python layer decides the stop and
target** and enforces them with real Coinbase orders. TradingView is no longer in charge
of risk.

## Layout

```
app/
  main.py            FastAPI receiver: validate payload, check token, dispatch
  models.py          Alert schema (your original token/action/symbol/timeframe/price + optional sl/tp/risk/size)
  config.py          Settings from .env (DRY_RUN defaults to true)
  coinbase_client.py coinbase-advanced-py wrapper (market/limit/stop-limit; DRY_RUN aware)
  risk.py            position sizing + SL/TP derivation
  executor.py        orchestrates entry + bracket; OCO reconciliation left as a TODO
tests/test_webhook.py  DRY_RUN smoke test (no keys needed)
cloudflared.md       how to expose the receiver + the TradingView alert message
```

## Quick start (safe, no keys)

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # leave DRY_RUN="true", set WEBHOOK_TOKEN
uvicorn app.main:app --port 8000
# POST a test alert:
curl -X POST localhost:8000/webhook -H 'Content-Type: application/json' \
  -d '{"token":"<your token>","action":"buy","symbol":"BTC-USD","price":50000,"stop_loss":49000,"take_profit":52000}'
```

Run the tests: `DRY_RUN=true WEBHOOK_TOKEN=test pytest -q`

## Going live (later)

1. Create a Coinbase **CDP API key** and put the key name + EC private key in `.env`.
2. Flip `DRY_RUN="false"` and trade **tiny** sizes first.
3. Implement `Executor.reconcile_oco()` — a WebSocket/poll watcher that cancels the
   sibling leg when TP or SL fills (Coinbase has no native OCO/bracket).

## Known limitations / decisions to make

- **Spot can't short.** On Coinbase spot, `sell`/`close` flattens a long — it doesn't open
  a short. For real shorting you'd need Coinbase derivatives/perps (region/eligibility
  dependent). The code is structured so that's where you'd extend.
- **Stop-limit ≠ guaranteed fill.** In a fast move a stop-limit can be skipped; consider a
  market-out fallback in the OCO watcher.
- **OCO is your job.** TP and SL are placed as two independent orders; you must cancel the
  other when one fills (see the TODO).
- **No real sizing data in DRY_RUN.** Balances/prices are stubbed; always pass `price`
  (and ideally `stop_loss`) in dry-run tests.

## Carried over from the original project

- The alert payload schema (`token`, `action`, `symbol`, `timeframe`, `price`).
- The cloudflared tunnel approach (see `cloudflared.md`).
