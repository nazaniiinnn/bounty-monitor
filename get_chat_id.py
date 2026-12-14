import os
import requests
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")

url = f"https://api.telegram.org/bot{BOT_TOKEN}/getUpdates"

response = requests.get(url, timeout=15)
data = response.json()

if data.get("ok"):
    for update in data["result"]:
        message = update.get("message", {})
        chat = message.get("chat", {})

        print("Chat ID:", chat.get("id"))
        print("Message:", message.get("text"))
else:
    print("Error:", data.get("description"))
