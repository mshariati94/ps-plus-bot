import os
import requests
from flask import Flask, request, jsonify

app = Flask(__name__)

BOT_TOKEN = os.getenv("8877018791:AAFGTqJ_BY4kCtbijaswNWXw0m6lA8IGdD4", "").strip()
ADMIN_USERNAME = os.getenv("sonydigitall", "").strip().lstrip("@")
ADMIN_ID = os.getenv("ADMIN_ID", "").strip()
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET", "").strip()

TGJU_API = (
    "https://api.tgju.org/v1/market/indicator/"
    "summary-table-data/price_dollar_rl"
)

PS_PLUS = {
    "Essential": {
        "1 ماهه": 10.99,
        "3 ماهه": 27.99,
        "12 ماهه": 79.99,
    },
    "Extra": {
        "1 ماهه": 16.99,
        "3 ماهه": 43.99,
        "12 ماهه": 134.99,
    },
    "Premium": {
        "1 ماهه": 19.99,
        "3 ماهه": 54.99,
        "12 ماهه": 159.99,
    },
}


def tg_api(method, payload=None):
    if not BOT_TOKEN:
        raise RuntimeError("BOT_TOKEN is not configured.")

    url = f"https://api.telegram.org/bot{BOT_TOKEN}/{method}"
    response = requests.post(url, json=payload or {}, timeout=20)
    response.raise_for_status()
    data = response.json()

    if not data.get("ok"):
        raise RuntimeError(f"Telegram API error: {data}")

    return data


def get_dollar_price():
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 Chrome/120.0 Safari/537.36"
        ),
        "Accept": "application/json",
    }

    response = requests.get(
        TGJU_API,
        params={"lang": "fa", "length": 1},
        headers=headers,
        timeout=15,
    )
    response.raise_for_status()

    data = response.json()
    rows = data.get("data")

    if not rows:
        raise RuntimeError(f"TGJU returned no data: {data}")

    row = rows[0]
    if not isinstance(row, list) or len(row) < 4:
        raise RuntimeError(f"Unexpected TGJU row: {row}")

    # The endpoint returns OHLC-style rows; close is index 3.
    value = str(row[3]).replace(",", "").replace("٬", "").strip()
    return float(value)


def fmt(number):
    return f"{number:,.0f}".translate(
        str.maketrans("0123456789,", "۰۱۲۳۴۵۶۷۸۹٬")
    )


def main_menu():
    return {
        "inline_keyboard": [
            [{"text": "🟦 Essential", "callback_data": "plan:Essential"}],
            [{"text": "🟩 Extra", "callback_data": "plan:Extra"}],
            [{"text": "🟪 Premium", "callback_data": "plan:Premium"}],
        ]
    }


def admin_button():
    if ADMIN_USERNAME:
        return {"text": "📩 ارتباط با ادمین", "url": f"https://t.me/{ADMIN_USERNAME}"}

    if ADMIN_ID:
        return {"text": "📩 ارتباط با ادمین", "url": f"tg://user?id={ADMIN_ID}"}

    return None


def plan_keyboard():
    rows = [
        [{"text": "🔙 بازگشت به منو", "callback_data": "main_menu"}]
    ]
    admin = admin_button()
    if admin:
        rows.append([admin])
    return {"inline_keyboard": rows}


def send_main_menu(chat_id, message_id=None):
    text = "🎮 PlayStation Plus\n\nنسخه مورد نظر خود را انتخاب کنید:"
    payload = {
        "chat_id": chat_id,
        "text": text,
        "reply_markup": main_menu(),
    }

    if message_id:
        payload["message_id"] = message_id
        return tg_api("editMessageText", payload)

    return tg_api("sendMessage", payload)


def show_plan(chat_id, plan_name, message_id=None):
    dollar = get_dollar_price()

    text = f"🎮 PlayStation Plus {plan_name}\n\n"

    for period, usd in PS_PLUS[plan_name].items():
        rial = dollar * usd
        text += (
            f"▫️ {period}\n"
            f"💵 ${usd:.2f}\n"
            f"💰 {fmt(rial)} ریال\n\n"
        )

    text += "━━━━━━━━━━━━━━━━\n🇺🇸 Region: US"

    payload = {
        "chat_id": chat_id,
        "text": text,
        "reply_markup": plan_keyboard(),
    }

    if message_id:
        payload["message_id"] = message_id
        return tg_api("editMessageText", payload)

    return tg_api("sendMessage", payload)


def process_update(update):
    if "message" in update:
        message = update["message"]
        chat_id = message["chat"]["id"]
        text = (message.get("text") or "").strip().lower()

        if text.startswith("/start") or text.startswith("/menu"):
            send_main_menu(chat_id)
            return

        # Optional: any unknown command/text sends the menu.
        send_main_menu(chat_id)
        return

    if "callback_query" in update:
        query = update["callback_query"]
        query_id = query["id"]
        data = query.get("data", "")
        message = query.get("message", {})
        chat_id = message.get("chat", {}).get("id")
        message_id = message.get("message_id")

        try:
            tg_api("answerCallbackQuery", {"callback_query_id": query_id})

            if data == "main_menu":
                send_main_menu(chat_id, message_id)
                return

            if data.startswith("plan:"):
                plan_name = data.split(":", 1)[1]
                if plan_name not in PS_PLUS:
                    raise RuntimeError("Unknown plan.")
                show_plan(chat_id, plan_name, message_id)
                return

        except Exception as exc:
            print("Callback error:", repr(exc))
            try:
                tg_api(
                    "answerCallbackQuery",
                    {
                        "callback_query_id": query_id,
                        "text": "❌ خطا در دریافت قیمت",
                        "show_alert": True,
                    },
                )
            except Exception:
                pass


@app.get("/")
def health():
    return jsonify({"status": "ok", "service": "PS Plus Telegram Bot"})


@app.get("/health")
def health2():
    return jsonify({"status": "ok"})


@app.post("/telegram/webhook")
def telegram_webhook():
    if WEBHOOK_SECRET:
        received = request.headers.get("X-Telegram-Bot-Api-Secret-Token", "")
        if received != WEBHOOK_SECRET:
            return jsonify({"error": "unauthorized"}), 401

    update = request.get_json(silent=True)
    if not update:
        return jsonify({"ok": True})

    try:
        process_update(update)
    except Exception as exc:
        print("Update error:", repr(exc))

    return jsonify({"ok": True})


def configure_webhook():
    if not BOT_TOKEN:
        print("BOT_TOKEN is not configured; webhook not set.")
        return

    external_url = os.getenv("RENDER_EXTERNAL_URL", "").rstrip("/")
    if not external_url:
        print("RENDER_EXTERNAL_URL is not available; skipping webhook setup.")
        return

    webhook_url = f"{external_url}/telegram/webhook"
    payload = {"url": webhook_url}

    if WEBHOOK_SECRET:
        payload["secret_token"] = WEBHOOK_SECRET

    try:
        result = tg_api("setWebhook", payload)
        print("Telegram webhook configured:", result)
    except Exception as exc:
        print("Webhook setup failed:", repr(exc))


# Render imports app for Gunicorn, so configure once at import/startup.
configure_webhook()


if __name__ == "__main__":
    port = int(os.getenv("PORT", "10000"))
    app.run(host="0.0.0.0", port=port)
