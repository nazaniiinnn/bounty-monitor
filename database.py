
import os
from dotenv import load_dotenv
from supabase import create_client

load_dotenv()

url = os.getenv("SUPABASE_URL")
key = os.getenv("SUPABASE_SECRET_KEY")

if not url or not key:
    raise RuntimeError("Supabase credentials are missing")

supabase = create_client(url, key)

PLATFORMS = (
    "hackerone",
    "bugcrowd",
    "intigriti",
    "yeswehack",
)


def register_user(chat_id):
    chat_id = int(chat_id)

    existing = (
        supabase.table("users")
        .select("chat_id")
        .eq("chat_id", chat_id)
        .limit(1)
        .execute()
    )

    if not existing.data:
        supabase.table("users").insert({
            "chat_id": chat_id,
            "is_active": True
        }).execute()

        supabase.table("user_platforms").insert([
            {
                "chat_id": chat_id,
                "platform": platform
            }
            for platform in PLATFORMS
        ]).execute()

    else:
        supabase.table("users").update({
            "is_active": True
        }).eq("chat_id", chat_id).execute()


def set_platforms(chat_id, platforms):
    chat_id = int(chat_id)
    selected = set(platforms)

    if not selected.issubset(PLATFORMS):
        raise ValueError("Invalid platform")

    supabase.table("user_platforms").delete().eq(
        "chat_id", chat_id
    ).execute()

    if selected:
        supabase.table("user_platforms").insert([
            {
                "chat_id": chat_id,
                "platform": platform
            }
            for platform in sorted(selected)
        ]).execute()


def get_user_platforms(chat_id):
    response = (
        supabase.table("user_platforms")
        .select("platform")
        .eq("chat_id", int(chat_id))
        .execute()
    )

    return [row["platform"] for row in response.data]


def get_active_users():
    response = (
        supabase.table("users")
        .select("chat_id")
        .eq("is_active", True)
        .execute()
    )

    return [row["chat_id"] for row in response.data]


def deactivate_user(chat_id):
    supabase.table("users").update({
        "is_active": False
    }).eq("chat_id", int(chat_id)).execute()


def is_notification_sent(report_id, chat_id, chunk_index):
    response = (
        supabase.table("notification_deliveries")
        .select("report_id")
        .eq("report_id", report_id)
        .eq("chat_id", int(chat_id))
        .eq("chunk_index", chunk_index)
        .limit(1)
        .execute()
    )

    return bool(response.data)


def mark_notification_sent(report_id, chat_id, chunk_index):
    supabase.table("notification_deliveries").upsert(
        {
            "report_id": report_id,
            "chat_id": int(chat_id),
            "chunk_index": chunk_index
        },
        on_conflict="report_id,chat_id,chunk_index"
    ).execute()


if __name__ == "__main__":
    print("[+] Supabase database module is ready!")
