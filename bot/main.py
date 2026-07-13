import logging
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
from telegram.helpers import escape_markdown

import bot.config as config
from bot.rate_limiter import rate_limiter
import bot.database as database
import bot.persona as persona

# Set up logging configuration
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
)
logger = logging.getLogger(__name__)

async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /start command in chat."""
    await update.message.reply_text(
        "Assalomu alaykum! Men 'Be in 21st Century' loyihasining aqlli sharhlar botiman. "
        "Men guruhdagi munozara va izohlarga o'zbek tilida texnologik mentordek javob beraman."
    )

async def stats_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Admin only: display quick comments and bot response statistics."""
    user_id = update.message.from_user.id
    if user_id not in config.AUTHORIZED_ADMIN_IDS:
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
        logger.error(f"Error fetching stats: {e}")
        await update.message.reply_text(f"Statistikani yuklashda xatolik: {e}")

async def handle_group_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Monitor discussion group, retrieve database context and reply to user comments."""
    message = update.message
    if not message or not message.text:
        return

    # Check if the message is a reply to another message
    if not message.reply_to_message:
        return

    reply_to = message.reply_to_message
    
    # Identify channel post ID from forward header if available
    post_id = reply_to.forward_from_message_id
    
    # Fetch the original channel post summary from the database
    original_post_text = ""
    conn = database.get_db_connection()
    try:
        with conn.cursor() as cur:
            if post_id:
                cur.execute("SELECT uzbek_summary FROM posts WHERE post_id = %s;", (post_id,))
                res = cur.fetchone()
                if res:
                    original_post_text = res[0]
            
            # If not found by ID or no ID was forwarded, search by text similarity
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
        logger.error(f"Error querying original post: {e}")
    finally:
        conn.close()

    # Fallback to the text of the message replied to if database entry doesn't exist
    if not original_post_text:
        original_post_text = reply_to.text or reply_to.caption or ""

    if not original_post_text.strip():
        # If no post context can be established, skip auto-reply
        return

    # Enforce Anti-Spam Rate Limit Guardrail
    user_id = message.from_user.id
    if not rate_limiter.is_allowed(user_id):
        logger.warning(f"User {user_id} was rate limited in chat {message.chat_id}.")
        # Quietly log comment as unresponded
        database.log_comment(post_id or 0, user_id, message.text, responded=False, response_text="RATE_LIMITED")
        return

    # Fetch similar historical posts context (Memory Layer)
    historical_context = database.find_similar_posts(message.text, limit=2)
    
    # Filter out current post if it was returned in the historical search
    historical_context = [p for p in historical_context if p.get("post_id") != post_id]

    # Generate Uzbek Mentor Response using OpenAI/Gemini
    response_text = persona.generate_reply(message.text, original_post_text, historical_context)

    # Send response as a reply to the user comment
    try:
        # Try sending using Markdown parse mode for rich styling
        await message.reply_text(response_text, parse_mode="Markdown")
    except Exception as markdown_err:
        logger.warning(f"Failed to send with Markdown parsing: {markdown_err}. Retrying as plain text...")
        try:
            # Fallback to plain text on Markdown syntax failures
            await message.reply_text(response_text)
        except Exception as retry_err:
            logger.error(f"Fallback send failed: {retry_err}")
            return

    # Log the successful comment transaction
    database.log_comment(post_id or 0, user_id, message.text, responded=True, response_text=response_text)

def main():
    """Main runner for the Telegram comments bot application."""
    # Ensure environment validation is complete before starting
    logger.info("Initializing Telegram Comments Bot application...")
    
    # Initialize the Application builder with Telegram Token
    application = Application.builder().token(config.TELEGRAM_BOT_TOKEN).build()

    # Register start command and admin statistics checker
    application.add_handler(CommandHandler("start", start_command))
    application.add_handler(CommandHandler("stats", stats_command))

    # Add MessageHandler listening for group text messages replying to channel posts
    group_filter = filters.Chat(chat_id=int(config.TELEGRAM_GROUP_ID)) & filters.TEXT & ~filters.COMMAND
    application.add_handler(MessageHandler(group_filter, handle_group_message))

    logger.info("Bot is active and polling discussion group updates...")
    application.run_polling()

if __name__ == "__main__":
    main()
