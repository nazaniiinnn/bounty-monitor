
import os
import logging

from dotenv import load_dotenv
from telegram import (
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
)
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    ContextTypes,
)

from database import (
    register_user,
    set_platforms,
    get_user_platforms,
    deactivate_user,
    PLATFORMS,
)


load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")

if not BOT_TOKEN:
    raise RuntimeError("BOT_TOKEN is missing from .env")


logging.basicConfig(
    format="%(asctime)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)

logger = logging.getLogger(__name__)

PLATFORM_NAMES = {
    "hackerone": "HackerOne",
    "bugcrowd": "Bugcrowd",
    "intigriti": "Intigriti",
    "yeswehack": "YesWeHack",
}

# Temporary selections while the settings menu is open.
pending_selections = {}


def is_private(update):
    return (
        update.effective_chat is not None
        and update.effective_chat.type == "private"
    )


def build_keyboard(selected):
    keyboard = []

    for platform in PLATFORMS:
        mark = "✅" if platform in selected else "⬜"

        keyboard.append([
            InlineKeyboardButton(
                f"{mark} {PLATFORM_NAMES[platform]}",
                callback_data=f"toggle:{platform}",
            )
        ])

    keyboard.append([
        InlineKeyboardButton(
            "💾 Save",
            callback_data="save",
        ),
        InlineKeyboardButton(
            "❌ Cancel",
            callback_data="cancel",
        ),
    ])

    return InlineKeyboardMarkup(keyboard)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_private(update):
        return

    chat_id = update.effective_user.id

    try:
        register_user(chat_id)

        await update.message.reply_text(
            "Welcome to Norynix Bounty Monitor!\n\n"
            "Your account has been registered.\n"
            "All four platforms are enabled by default.\n\n"
            "Use /settings to customize your platforms.\n"
            "Use /status to view your settings.\n"
            "Use /help to see available commands."
        )

    except Exception as error:
        logger.error("Registration failed: %s", type(error).__name__)

        await update.message.reply_text(
            "Registration failed. Please try again later."
        )


async def settings(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_private(update):
        return

    chat_id = update.effective_user.id

    try:
        selected = get_user_platforms(chat_id)

        pending_selections[chat_id] = set(selected)

        await update.message.reply_text(
            "Select the platforms you want to monitor:",
            reply_markup=build_keyboard(selected),
        )

    except Exception as error:
        logger.error("Settings error: %s", type(error).__name__)

        await update.message.reply_text(
            "Could not load your settings. Use /start first."
        )


async def button_handler(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
):
    query = update.callback_query
    await query.answer()

    if not query.message or query.message.chat.type != "private":
        return

    chat_id = query.from_user.id

    if chat_id not in pending_selections:
        await query.edit_message_text(
            "This menu has expired. Use /settings again."
        )
        return

    data = query.data

    if data.startswith("toggle:"):
        platform = data.split(":", 1)[1]

        if platform not in PLATFORMS:
            return

        selected = pending_selections[chat_id]

        if platform in selected:
            selected.remove(platform)
        else:
            selected.add(platform)

        await query.edit_message_reply_markup(
            reply_markup=build_keyboard(selected)
        )

    elif data == "save":
        try:
            selected = pending_selections[chat_id]

            set_platforms(chat_id, selected)

            pending_selections.pop(chat_id, None)

            names = [
                PLATFORM_NAMES[p]
                for p in PLATFORMS
                if p in selected
            ]

            message = (
                "Your settings have been saved!\n\n"
                "Enabled platforms:\n"
                + ("\n".join(f"• {name}" for name in names)
                   if names else "None")
            )

            await query.edit_message_text(message)

        except Exception as error:
            logger.error("Saving settings failed: %s", type(error).__name__)

            await query.edit_message_text(
                "Could not save your settings. Please try again."
            )

    elif data == "cancel":
        pending_selections.pop(chat_id, None)

        await query.edit_message_text(
            "Settings changes cancelled."
        )


async def status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_private(update):
        return

    chat_id = update.effective_user.id

    try:
        selected = get_user_platforms(chat_id)

        names = [
            PLATFORM_NAMES[p]
            for p in PLATFORMS
            if p in selected
        ]

        message = (
            "Your enabled platforms:\n\n"
            + ("\n".join(f"• {name}" for name in names)
               if names else "No platform selected.")
        )

        await update.message.reply_text(message)

    except Exception as error:
        logger.error("Status error: %s", type(error).__name__)

        await update.message.reply_text(
            "Could not retrieve your status. Use /start first."
        )


async def stop(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_private(update):
        return

    chat_id = update.effective_user.id

    try:
        deactivate_user(chat_id)
        pending_selections.pop(chat_id, None)

        await update.message.reply_text(
            "Your notifications have been disabled.\n"
            "Use /start to reactivate them."
        )

    except Exception as error:
        logger.error("Deactivation failed: %s", type(error).__name__)

        await update.message.reply_text(
            "Could not disable notifications. Please try again."
        )


async def help_command(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
):
    if not is_private(update):
        return

    await update.message.reply_text(
        "NORYNIX BOUNTY MONITOR\n\n"
        "/start - Register or reactivate\n"
        "/settings - Choose platforms\n"
        "/status - View selected platforms\n"
        "/stop - Disable notifications\n"
        "/help - Show this message"
    )


async def error_handler(
    update: object,
    context: ContextTypes.DEFAULT_TYPE,
):
    error = context.error

    logger.error(
        "Telegram handler error: %s",
        type(error).__name__ if error else "UnknownError",
    )


def main():
    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("settings", settings))
    app.add_handler(CommandHandler("status", status))
    app.add_handler(CommandHandler("stop", stop))
    app.add_handler(CommandHandler("help", help_command))

    app.add_handler(CallbackQueryHandler(button_handler))
    app.add_error_handler(error_handler)

    print("[+] Norynix Telegram Bot is starting...")

    app.run_polling()


if __name__ == "__main__":
    main()
