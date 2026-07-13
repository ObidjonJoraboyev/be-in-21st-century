import logging
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

import bot.config as config
from bot.rate_limiter import rate_limiter
import bot.database as database
import bot.persona as persona
import bot.pipeline as pipeline

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
)
logger = logging.getLogger(__name__)


def is_admin(user_id: int) -> bool:
    return user_id in config.AUTHORIZED_ADMIN_IDS


async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Assalomu alaykum! Men 'Be in 21st Century' loyihasining aqlli sharhlar botiman. "
        "Men guruhdagi munozara va izohlarga o'zbek tilida texnologik mentordek javob beraman."
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.message.from_user.id):
        return
    await update.message.reply_text(
        "Admin buyruqlari:\n\n"
        "Link yuboring — YouTube, Instagram, Telegram post linkini yuboring, "
        "bot avtomatik summarize qilib kanalga post qiladi.\n\n"
        "Boshqa kanal postini forward qiling — matnini summarize qiladi.\n\n"
        "Oddiy matn yuboring — matnni post formatiga o'girib kanalga tashlaydi.\n\n"
        "/stats — bot statistikasi\n"
        "/help — shu yordam"
    )


async def stats_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.message.from_user.id
    if not is_admin(user_id):
        await update.message.reply_text("Kechirasiz, siz ushbu buyruqni bajarish huquqiga ega emassiz.")
        return

    try:
        conn = database.get_db_connection()
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) FROM posts;")
            total_posts = cur.fetchone()[0]

            cur.execute("SELECT COUNT(*), SUM(CASE WHEN responded = TRUE THEN 1 ELSE 0 END) FROM comment_logs;")
            total_comments, responded_comments = cur.fetchone()
            responded_comments = responded_comments or 0
        conn.close()

        stats_text = (
            f"📈 *Tizim statistikasi:*\n\n"
            f"• Saqlangan jami postlar: {total_posts}\n"
            f"• Jami izohlar: {total_comments}\n"
            f"• Bot tomonidan javob berildi: {responded_comments}\n"
            f"• Javob berish ulushi: {(responded_comments/max(total_comments, 1))*100:.1f}%\n"
        )
        await update.message.reply_text(stats_text, parse_mode="Markdown")
    except Exception as e:
        logger.error("Error fetching stats: %s", e)
        await update.message.reply_text(f"Statistikani yuklashda xatolik: {e}")


async def handle_admin_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle direct messages from admins — links, forwarded posts, or raw text."""
    message = update.message
    if not message:
        return

    user_id = message.from_user.id
    if not is_admin(user_id):
        return

    source_text = None

    if message.forward_from_chat or message.forward_origin:
        source_text = message.text or message.caption or ""
        if not source_text.strip():
            await message.reply_text("Forward qilingan postda matn topilmadi.")
            return
    elif message.text:
        source_text = message.text
    elif message.caption:
        source_text = message.caption

    if not source_text or not source_text.strip():
        return

    source_type = pipeline.detect_source_type(source_text)
    type_labels = {
        "youtube": "YouTube",
        "instagram": "Instagram",
        "telegram": "Telegram post",
        "text": "Matn",
        "url": "Link",
    }
    label = type_labels.get(source_type, "Kontent")

    status_msg = await message.reply_text(f"⏳ {label} qayta ishlanmoqda...")

    try:
        content, original_url = pipeline.extract_content(source_text)
        await status_msg.edit_text(f"⏳ Summarize qilinmoqda...")
        summary = pipeline.summarize(content)
        await status_msg.edit_text(f"⏳ Kanalga post qilinmoqda...")
        message_id = pipeline.publish_to_channel(summary)
        pipeline.save_post(message_id, original_url, summary)

        await status_msg.edit_text(
            f"✅ Post muvaffaqiyatli yuborildi!\n\n"
            f"📌 Manba: {label}\n"
            f"🆔 Post ID: {message_id}"
        )
    except Exception as e:
        logger.error("Pipeline xatolik: %s", e)
        await status_msg.edit_text(f"❌ Xatolik yuz berdi: {e}")


async def handle_group_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Monitor discussion group and reply to user comments."""
    message = update.message
    if not message or not message.text:
        return

    if not message.reply_to_message:
        return

    reply_to = message.reply_to_message

    post_id = reply_to.forward_from_message_id

    original_post_text = ""
    conn = database.get_db_connection()
    try:
        with conn.cursor() as cur:
            if post_id:
                cur.execute("SELECT uzbek_summary FROM posts WHERE post_id = %s;", (post_id,))
                res = cur.fetchone()
                if res:
                    original_post_text = res[0]

            if not original_post_text and (reply_to.text or reply_to.caption):
                source_text = reply_to.text or reply_to.caption or ""
                cur.execute("""
                    SELECT uzbek_summary, post_id FROM posts
                    ORDER BY (embedding <=> %s::vector) ASC LIMIT 1;
                """, (database.generate_embedding(source_text),))
                res = cur.fetchone()
                if res:
                    original_post_text = res[0]
                    post_id = res[1]
    except Exception as e:
        logger.error("Error querying original post: %s", e)
    finally:
        conn.close()

    if not original_post_text:
        original_post_text = reply_to.text or reply_to.caption or ""

    if not original_post_text.strip():
        return

    user_id = message.from_user.id
    if not rate_limiter.is_allowed(user_id):
        logger.warning("User %d was rate limited in chat %d.", user_id, message.chat_id)
        database.log_comment(post_id or 0, user_id, message.text, responded=False, response_text="RATE_LIMITED")
        return

    historical_context = database.find_similar_posts(message.text, limit=2)
    historical_context = [p for p in historical_context if p.get("post_id") != post_id]

    response_text = persona.generate_reply(message.text, original_post_text, historical_context)

    try:
        await message.reply_text(response_text, parse_mode="Markdown")
    except Exception:
        try:
            await message.reply_text(response_text)
        except Exception as retry_err:
            logger.error("Fallback send failed: %s", retry_err)
            return

    database.log_comment(post_id or 0, user_id, message.text, responded=True, response_text=response_text)


def main():
    logger.info("Initializing Telegram Comments Bot application...")

    application = Application.builder().token(config.TELEGRAM_BOT_TOKEN).build()

    application.add_handler(CommandHandler("start", start_command))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("stats", stats_command))

    # Admin DM handler — private chat messages with links, forwards, or text
    admin_dm_filter = filters.ChatType.PRIVATE & filters.TEXT & ~filters.COMMAND
    admin_forward_filter = filters.ChatType.PRIVATE & filters.FORWARDED
    application.add_handler(MessageHandler(admin_dm_filter, handle_admin_message))
    application.add_handler(MessageHandler(admin_forward_filter, handle_admin_message))

    # Group comment handler
    group_filter = filters.Chat(chat_id=int(config.TELEGRAM_GROUP_ID)) & filters.TEXT & ~filters.COMMAND
    application.add_handler(MessageHandler(group_filter, handle_group_message))

    logger.info("Bot is active and polling...")
    application.run_polling()


if __name__ == "__main__":
    main()
