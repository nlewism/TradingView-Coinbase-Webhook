# Exposing the webhook with cloudflared (carried over from the original project)

```bash
# 1. Start the receiver
uvicorn app.main:app --host 0.0.0.0 --port 8000

# 2. In another terminal, open a tunnel and copy the printed https URL
cloudflared tunnel --url http://localhost:8000
```

Put the resulting URL in each TradingView alert's "Webhook URL" as:
`https://<random>.trycloudflare.com/webhook`

Quick-test URLs are ephemeral. For something stable, use a named cloudflared tunnel
with your own domain, or host the app on a small VPS / Render / Fly.io.

## Alert message (TradingView "Message" box)
```json
{"token":"YOUR_WEBHOOK_TOKEN","action":"buy","symbol":"BTC-USD","timeframe":"{{interval}}","price":{{close}},"stop_loss":{{plot_0}},"take_profit":{{plot_1}}}
```
`stop_loss`/`take_profit` are optional — omit them to use the % defaults in `.env`.
