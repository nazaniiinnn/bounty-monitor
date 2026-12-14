
import os
import json
import hashlib
import requests

from pathlib import Path
from dotenv import load_dotenv

from database import (
    get_active_users,
    get_user_platforms,
    is_notification_sent,
    mark_notification_sent,
)


BASE_DIR = Path(__file__).resolve().parent

load_dotenv(BASE_DIR / ".env")

BOT_TOKEN = os.getenv("BOT_TOKEN")

REPORT_FILE = BASE_DIR / "history" / "latest_changes.json"

MAX_MESSAGE_LENGTH = 3800

PLATFORM_NAMES = {
    "hackerone": "HackerOne",
    "bugcrowd": "Bugcrowd",
    "intigriti": "Intigriti",
    "yeswehack": "YesWeHack",
}


def generate_report_id(data):
    serialized = json.dumps(
        data,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False
    )

    return hashlib.sha256(
        serialized.encode("utf-8")
    ).hexdigest()


def send_telegram(chat_id, message):
    if not BOT_TOKEN:
        print("[-] BOT_TOKEN is missing!")
        return False

    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"

    try:
        response = requests.post(
            url,
            json={
                "chat_id": chat_id,
                "text": message
            },
            timeout=20
        )

        response.raise_for_status()

        result = response.json()

        if not result.get("ok"):
            print("[-] Telegram rejected a message")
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

        lines.append(
            f"[{PLATFORM_NAMES.get(platform, platform.upper())}]"
        )

        for item in added:
            name = item["program"].get("name", "Unknown")
            lines.append(f"+ New program: {name}")

        for item in removed:
            name = item["program"].get("name", "Unknown")
            lines.append(f"- Removed program: {name}")

        for item in modified:
            lines.append(
                f"* Modified: {item.get('name', 'Unknown')}"
            )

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
                chunks.append(line[start:start + max_length])

            continue

        candidate = f"{current}\n{line}" if current else line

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
    if not BOT_TOKEN:
        print("[-] BOT_TOKEN is missing!")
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

    try:
        users = get_active_users()

    except Exception as error:
        print("[-] Database error:", type(error).__name__)
        return False

    if not users:
        print("[+] No active users found.")
        return True

    print(f"[+] Active users: {len(users)}")

    successful_users = 0
    failed_users = 0
    skipped_users = 0

    for chat_id in users:

        try:
            selected = get_user_platforms(chat_id)

            if not selected:
                skipped_users += 1
                continue

            user_data = {
                platform: data[platform]
                for platform in selected
                if platform in data
            }

            if not user_data:
                skipped_users += 1
                continue

            report_id = generate_report_id(user_data)

            print(
                f"[+] User {chat_id} report ID: "
                f"{report_id[:12]}"
            )

            message = build_report(user_data)

            if not message:
                skipped_users += 1
                continue

            chunks = split_message(message)
            user_success = True
            sent_count = 0

            for index, chunk in enumerate(chunks, start=1):

                if is_notification_sent(
                    report_id,
                    chat_id,
                    index
                ):
                    continue

                if not send_telegram(chat_id, chunk):
                    print(
                        f"[-] Notification failed for user "
                        f"{chat_id}, chunk {index}/{len(chunks)}"
                    )
                    user_success = False
                    break

                mark_notification_sent(
                    report_id,
                    chat_id,
                    index
                )

                sent_count += 1

            if user_success:
                successful_users += 1
                print(
                    f"[+] User {chat_id}: "
                    f"{sent_count} new chunks sent"
                )
            else:
                failed_users += 1

        except Exception as error:
            print("[-] User notification error:", type(error).__name__)
            failed_users += 1

    print("\n--- Notification summary ---")
    print(f"[+] Successful users: {successful_users}")
    print(f"[-] Failed users: {failed_users}")
    print(f"[+] Skipped users: {skipped_users}")

    return failed_users == 0


if __name__ == "__main__":
    main()
