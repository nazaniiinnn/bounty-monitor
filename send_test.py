import os
import requests
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
CHAT_ID = os.getenv("CHAT_ID")

url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"

payload = {
    "chat_id": CHAT_ID,
    "text": "🚀 Norynix Bounty Monitor is online!\n\nTelegram connection successful."
}

try:
    response = requests.post(url, json=payload, timeout=15)
    data = response.json()

    if data.get("ok"):
        print("[+] Test message sent successfully!")
    else:
        print("[-] Error:", data.get("description"))

except requests.RequestException as error:
    print("[-] Connection error:", type(error).__name__)
