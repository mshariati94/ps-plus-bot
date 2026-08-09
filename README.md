# PlayStation Plus Telegram Bot - Render

این نسخه برای Render به صورت Web Service + Telegram Webhook آماده شده است.
دیگر لازم نیست `python bot.py` روی کامپیوتر شما اجرا شود.

## Environment Variables

در Render این موارد را تنظیم کنید:

- BOT_TOKEN = توکن BotFather
- ADMIN_USERNAME = username ادمین بدون @ (اختیاری)
- ADMIN_ID = ID عددی ادمین (اختیاری)
- WEBHOOK_SECRET = Render خودش با render.yaml تولید می‌کند

برای دکمه ارتباط با ادمین، بهتر است ADMIN_USERNAME را وارد کنید.

## Render

Build Command:
pip install -r requirements.txt

Start Command:
gunicorn app:app

Health Check:
 /health

## رفتار ربات

/start یا /menu:
- Essential
- Extra
- Premium

هر پلن قیمت 1، 3 و 12 ماهه را به ریال نشان می‌دهد.
نرخ دلار به کاربر نمایش داده نمی‌شود و فقط برای محاسبه استفاده می‌شود.

قیمت‌های PS Plus داخل `app.py` قرار دارند.
