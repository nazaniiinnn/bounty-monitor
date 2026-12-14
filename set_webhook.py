import os
import requests
from dotenv import load_dotenv

load_dotenv()

token = os.getenv("BOT_TOKEN")
secret = os.getenv("TELEGRAM_WEBHOOK_SECRET")

if not token or not secret:
    raise RuntimeError("Missing credentials")

url = "https://api.telegram.org/bot" + token + "/setWebhook"

response = requests.post(
    url,
    json={
        "url": "https://dark-hall-9b0f.ntw-nazanin.workers.dev/webhook",
        "secret_token": secret,
        "drop_pending_updates": True,
    },
    timeout=20,
)

data = response.json()
print("Webhook registration:", data.get("description", data.get("ok")))
