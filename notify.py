
import os
import json
import requests

from pathlib import Path
from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parent

load_dotenv(BASE_DIR / ".env")

BOT_TOKEN = os.getenv("BOT_TOKEN")
CHAT_ID = os.getenv("CHAT_ID")

REPORT_FILE = BASE_DIR / "history" / "latest_changes.json"

MAX_MESSAGE_LENGTH = 3800


def send_telegram(message):
    if not BOT_TOKEN or not CHAT_ID:
        print("[-] BOT_TOKEN or CHAT_ID is missing!")
        return False

    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"

    try:
        response = requests.post(
            url,
            json={
                "chat_id": CHAT_ID,
                "text": message
            },
            timeout=15
        )

        response.raise_for_status()

        if not response.json().get("ok"):
            print("[-] Telegram API rejected the message")
            return False

        return True

    except requests.RequestException as error:
        print("[-] Telegram error:", type(error).__name__)
        return False

    except ValueError:
        print("[-] Invalid Telegram API response")
        return False


def build_report(data):
    lines = ["NORYNIX BOUNTY MONITOR", ""]
    total_changes = 0

    for platform, results in data.items():
        added = results["added_programs"]
        removed = results["removed_programs"]
        modified = results["modified_programs"]

        platform_total = (
            len(added) +
            len(removed) +
            len(modified)
        )

        if platform_total == 0:
            continue

        lines.append(f"[{platform.upper()}]")

        for item in added:
            name = item["program"].get("name", "Unknown")
            lines.append(f"+ New program: {name}")

        for item in removed:
            name = item["program"].get("name", "Unknown")
            lines.append(f"- Removed program: {name}")

        for item in modified:
            lines.append(f"* Modified: {item.get('name', 'Unknown')}")

            for scope, changes in item["changes"].items():

                for asset in changes["added"]:
                    lines.append(
                        f"  + {scope}: {asset['identifier']}"
                    )

                for asset in changes["removed"]:
                    lines.append(
                        f"  - {scope}: {asset['identifier']}"
                    )

                for asset in changes["modified"]:
                    lines.append(
                        f"  ~ {scope}: {asset['new']['identifier']}"
                    )

        lines.append("")
        total_changes += platform_total

    if total_changes == 0:
        return None

    lines.insert(1, f"Detected changes: {total_changes}")

    return "\n".join(lines)


def split_message(message, max_length=MAX_MESSAGE_LENGTH):
    chunks = []
    current = ""

    for line in message.splitlines():

        if len(line) > max_length:
            if current:
                chunks.append(current)
                current = ""

            for start in range(0, len(line), max_length):
                chunks.append(
                    line[start:start + max_length]
                )

            continue

        candidate = (
            f"{current}\n{line}"
            if current else line
        )

        if len(candidate) > max_length:
            if current:
                chunks.append(current)

            current = line

        else:
            current = candidate

    if current:
        chunks.append(current)

    return chunks


def main():
    if not BOT_TOKEN or not CHAT_ID:
        print("[-] BOT_TOKEN or CHAT_ID is missing!")
        return False

    if not REPORT_FILE.exists():
        print("[-] Change report not found!")
        return False

    try:
        with REPORT_FILE.open(encoding="utf-8") as file:
            data = json.load(file)

    except (OSError, json.JSONDecodeError) as error:
        print("[-] Report reading error:", type(error).__name__)
        return False

    message = build_report(data)

    if not message:
        print("[+] No changes detected. No notification sent.")
        return True

    chunks = split_message(message)

    print(f"[+] Messages to send: {len(chunks)}")

    for index, chunk in enumerate(chunks, start=1):

        if not send_telegram(chunk):
            print(f"[-] Failed to send message {index}")
            return False

        print(
            f"[+] Message {index}/{len(chunks)} sent!"
        )

    print("[+] Telegram notification completed successfully!")

    return True


if __name__ == "__main__":
    main()
