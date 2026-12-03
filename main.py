
import os
import sqlite3
import secrets
from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

TOKEN = os.getenv("BOT_TOKEN")
DB = "files.db"


def setup_db():
    with sqlite3.connect(DB) as con:
        con.execute("""
            CREATE TABLE IF NOT EXISTS files (
                code TEXT PRIMARY KEY,
                file_id TEXT,
                file_type TEXT
            )
        """)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "👋 Welcome to File Sharing Bot!\n\n"
        "Send me a photo, video, audio or document.\n"
        "I will give you a sharing code.\n\n"
        "To get a file, send:\n/get CODE"
    )


async def save_file(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = update.message

    if msg.document:
        file_id, file_type = msg.document.file_id, "document"
    elif msg.photo:
        file_id, file_type = msg.photo[-1].file_id, "photo"
    elif msg.video:
        file_id, file_type = msg.video.file_id, "video"
    elif msg.audio:
        file_id, file_type = msg.audio.file_id, "audio"
    elif msg.animation:
        file_id, file_type = msg.animation.file_id, "animation"
    else:
        return

    code = secrets.token_hex(4).upper()

    with sqlite3.connect(DB) as con:
        con.execute(
            "INSERT INTO files VALUES (?, ?, ?)",
            (code, file_id, file_type)
        )

    await msg.reply_text(
        f"✅ File saved successfully!\n\n"
        f"Your Share Code: {code}\n\n"
        f"Get this file using:\n/get {code}"
    )


async def get_file(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("Use: /get CODE")
        return

    code = context.args[0].upper()

    with sqlite3.connect(DB) as con:
        result = con.execute(
            "SELECT file_id, file_type FROM files WHERE code = ?",
            (code,)
        ).fetchone()

    if not result:
        await update.message.reply_text("❌ File not found!")
        return

    file_id, file_type = result
    chat_id = update.effective_chat.id

    send_methods = {
        "document": context.bot.send_document,
        "photo": context.bot.send_photo,
        "video": context.bot.send_video,
        "audio": context.bot.send_audio,
        "animation": context.bot.send_animation,
    }

    await send_methods[file_type](
        chat_id=chat_id,
        **{file_type: file_id}
    )


def main():
    if not TOKEN:
        raise RuntimeError("BOT_TOKEN is not configured")

    setup_db()

    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("get", get_file))
    app.add_handler(MessageHandler(
        filters.Document.ALL | filters.PHOTO | filters.VIDEO |
        filters.AUDIO | filters.ANIMATION,
        save_file
    ))

    print("Bot is running...")
    app.run_polling()


if __name__ == "__main__":
    main()
