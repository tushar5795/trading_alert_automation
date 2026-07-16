"""
TradingView → Telegram Alert Bridge
====================================
This server receives webhook alerts from TradingView
and forwards them to your Telegram chat.

SETUP INSTRUCTIONS:
1. Create Telegram bot:
   - Open Telegram → search @BotFather → /newbot
   - Follow prompts, copy the BOT_TOKEN it gives you
   - Send any message to your new bot
   - Visit: https://api.telegram.org/bot<BOT_TOKEN>/getUpdates
   - Copy your "chat":{"id": XXXXXXX} number = your CHAT_ID

2. Fill in BOT_TOKEN and CHAT_ID below

3. Deploy FREE on Railway.app:
   - Go to railway.app → New Project → Deploy from GitHub
   - Or use: railway.app → New Project → Empty Project → Add Service → paste this code
   - Railway gives you a public URL like: https://yourapp.railway.app

4. In TradingView:
   - Open any chart with our strategy loaded
   - Click "Alert" button (top toolbar)
   - Condition: "OB/FVG Long-Only Positional (NSE)" → "BUY Entry Alert"
   - Notifications: check "Webhook URL"
   - Paste your Railway URL + /webhook  e.g. https://yourapp.railway.app/webhook
   - Click Create
   - Repeat for each stock in your watchlist

5. Done! Every BUY signal fires → TradingView webhook → this server → Telegram message
"""

from flask import Flask, request, jsonify
import requests
import json
from datetime import datetime
import os

app = Flask(__name__)

# ─────────────────────────────────────────
# FILL THESE IN
# ─────────────────────────────────────────
BOT_TOKEN = os.environ.get("BOT_TOKEN", "YOUR_BOT_TOKEN_HERE")
CHAT_ID   = os.environ.get("CHAT_ID",   "YOUR_CHAT_ID_HERE")
# ─────────────────────────────────────────

TELEGRAM_URL = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"


def send_telegram(message: str):
    """Send a message to Telegram."""
    payload = {
        "chat_id": CHAT_ID,
        "text": message,
        "parse_mode": "HTML",
        "disable_web_page_preview": True
    }
    response = requests.post(TELEGRAM_URL, json=payload, timeout=10)
    return response.json()


def format_message(data: dict) -> str:
    """
    Format the TradingView alert into a clean Telegram message.
    TradingView sends the alert message as plain text in the request body,
    or as JSON if you configure it that way.
    """
    now = datetime.now().strftime("%d %b %Y %H:%M IST")

    # If TradingView sent raw text
    if isinstance(data, str):
        return (
            f"🟢 <b>BUY SIGNAL</b>\n"
            f"━━━━━━━━━━━━━━━━\n"
            f"{data}\n"
            f"━━━━━━━━━━━━━━━━\n"
            f"⏰ {now}"
        )

    # If TradingView sent JSON (configure message as JSON in TradingView alert)
    ticker  = data.get("ticker",  "Unknown")
    close   = data.get("close",   "—")
    sl      = data.get("sl",      "—")
    target  = data.get("target",  "—")
    score   = data.get("score",   "—")
    rr      = data.get("rr",      "1:3")
    tf      = data.get("interval","Daily")

    return (
        f"🟢 <b>BUY SIGNAL — {ticker}</b>\n"
        f"━━━━━━━━━━━━━━━━\n"
        f"📈 <b>Exchange:</b> NSE\n"
        f"⏱ <b>Timeframe:</b> {tf}\n"
        f"💰 <b>Entry:</b> ₹{close}\n"
        f"🛑 <b>Stop Loss:</b> ₹{sl}\n"
        f"🎯 <b>Target:</b> ₹{target}\n"
        f"📐 <b>R:R:</b> {rr}\n"
        f"⭐ <b>Score:</b> {score}/5\n"
        f"━━━━━━━━━━━━━━━━\n"
        f"✅ OB/FVG zone tapped\n"
        f"✅ Weekly EMA uptrend\n"
        f"✅ RSI pullback confirmed\n"
        f"✅ Volume surge detected\n"
        f"━━━━━━━━━━━━━━━━\n"
        f"⏰ {now}\n"
        f"⚠️ Always verify on chart before trading"
    )


@app.route("/webhook", methods=["POST"])
def webhook():
    """Receive TradingView alert and forward to Telegram."""
    try:
        # Try to parse as JSON first
        try:
            data = request.get_json(force=True)
        except Exception:
            data = request.data.decode("utf-8")

        message = format_message(data)
        result  = send_telegram(message)

        if result.get("ok"):
            return jsonify({"status": "sent", "ok": True}), 200
        else:
            return jsonify({"status": "telegram_error", "detail": result}), 500

    except Exception as e:
        return jsonify({"status": "error", "detail": str(e)}), 500


@app.route("/test", methods=["GET"])
def test():
    """Test endpoint — visit this URL to confirm the server is running."""
    result = send_telegram(
        "✅ <b>Bridge is working!</b>\n"
        "TradingView → Telegram connection confirmed.\n"
        "You will receive BUY alerts here."
    )
    return jsonify({"status": "test sent", "telegram": result})


@app.route("/", methods=["GET"])
def home():
    return jsonify({
        "status": "running",
        "endpoints": {
            "/webhook": "POST — receives TradingView alerts",
            "/test":    "GET  — sends a test Telegram message"
        }
    })


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    print(f"Bridge running on port {port}")
    print(f"Webhook URL: http://localhost:{port}/webhook")
    app.run(host="0.0.0.0", port=port, debug=False)
