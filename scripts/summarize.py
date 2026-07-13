#!/usr/bin/env python3
"""
CLI tool to summarize YouTube videos, Instagram posts/reels, or text files,
then publish the Uzbek summary to the Telegram channel and store in the database.

Usage:
    python3 scripts/summarize.py <youtube_url>
    python3 scripts/summarize.py <instagram_url>
    python3 scripts/summarize.py --file book_chapter.txt
    python3 scripts/summarize.py --text "Paste raw text here"

Options:
    --no-publish    Summarize only, don't post to Telegram
    --dry-run       Print the summary without publishing or saving to DB
"""

import argparse
import logging
import re
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent))

import bot.config as config
import bot.database as database

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

# LLM client setup
if config.LLM_PROVIDER == "openai":
    from openai import OpenAI
    llm_client = OpenAI(api_key=config.OPENAI_API_KEY)
elif config.LLM_PROVIDER == "gemini":
    import google.generativeai as genai
    genai.configure(api_key=config.GEMINI_API_KEY)

SUMMARIZE_SYSTEM_PROMPT = """Siz "Startup Things AI" / "21-Asr Mentori" ismli, O'zbekistonda yashaydigan tajribali texnologik mentorsiz.

Vazifangiz: Berilgan matnni (video transkript, kitob parchasi, maqola) o'zbek tilida qisqa, kuchli, amaliy post shaklida yozish.

Post formati:
1. Sarlavha (kuchli, diqqatni tortadigan)
2. 1-3 qisqa paragraf (asosiy g'oya)
3. Nima uchun muhim (1-2 jumla)
4. Bugungi amaliy qadam (1 jumla)
5. Muhokama uchun savol (ixtiyoriy)

Qoidalar:
- Robotik tarjimadan qoching. Tirik, tabiiy o'zbek tilida yozing.
- Professional slenglar ishlating: MVP, SaaS, B2B, Pitch Deck, Networking, Freelance, Monetizatsiya, CRM
- Post 150-300 so'z oralig'ida bo'lsin
- Har bir post o'quvchiga aniq qiymat bersin
- Oxirida muhokamaga undaydigan savol qo'shing
"""


def detect_source_type(source: str) -> str:
    if re.match(r"https?://(www\.)?(youtube\.com|youtu\.be)/", source):
        return "youtube"
    if re.match(r"https?://(www\.)?(instagram\.com|instagr\.am)/", source):
        return "instagram"
    return "url"


def extract_youtube_transcript(url: str) -> str:
    try:
        from youtube_transcript_api import YouTubeTranscriptApi
    except ImportError:
        logger.error("youtube-transcript-api kerak. O'rnating: pip install youtube-transcript-api")
        sys.exit(1)

    video_id = None
    patterns = [
        r"(?:v=|youtu\.be/)([a-zA-Z0-9_-]{11})",
        r"(?:shorts/)([a-zA-Z0-9_-]{11})",
    ]
    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            video_id = match.group(1)
            break

    if not video_id:
        logger.error("YouTube video ID aniqlanmadi: %s", url)
        sys.exit(1)

    logger.info("YouTube transcript yuklanmoqda: %s", video_id)

    try:
        transcript_list = YouTubeTranscriptApi.list_transcripts(video_id)
        try:
            transcript = transcript_list.find_transcript(["en", "uz", "ru"])
        except Exception:
            transcript = transcript_list.find_generated_transcript(["en", "uz", "ru"])

        entries = transcript.fetch()
        text = " ".join(entry.text for entry in entries)
        logger.info("Transcript olindi: %d belgi", len(text))
        return text

    except Exception as e:
        logger.error("YouTube transcript olishda xatolik: %s", e)
        sys.exit(1)


def extract_instagram_content(url: str) -> str:
    try:
        import instaloader
    except ImportError:
        logger.error("instaloader kerak. O'rnating: pip install instaloader")
        sys.exit(1)

    logger.info("Instagram kontent yuklanmoqda: %s", url)

    loader = instaloader.Instaloader(
        download_pictures=False,
        download_videos=False,
        download_video_thumbnails=False,
        download_comments=False,
        save_metadata=False,
    )

    shortcode = None
    match = re.search(r"/(p|reel|reels)/([A-Za-z0-9_-]+)", url)
    if match:
        shortcode = match.group(2)

    if not shortcode:
        logger.error("Instagram shortcode aniqlanmadi: %s", url)
        sys.exit(1)

    try:
        post = instaloader.Post.from_shortcode(loader.context, shortcode)
        parts = []

        if post.caption:
            parts.append(post.caption)

        if post.accessibility_caption:
            parts.append(f"[Rasm tavsifi: {post.accessibility_caption}]")

        if not parts:
            parts.append(f"Instagram post by @{post.owner_username}, {post.likes} likes, {post.comments} comments")

        text = "\n\n".join(parts)
        logger.info("Instagram kontent olindi: %d belgi", len(text))
        return text

    except Exception as e:
        logger.error("Instagram kontent olishda xatolik: %s", e)
        sys.exit(1)


def read_file_content(file_path: str) -> str:
    path = Path(file_path)
    if not path.exists():
        logger.error("Fayl topilmadi: %s", file_path)
        sys.exit(1)

    text = path.read_text(encoding="utf-8")
    logger.info("Fayl o'qildi: %s (%d belgi)", file_path, len(text))
    return text


def summarize_text(source_text: str) -> str:
    logger.info("LLM orqali summarizatsiya qilinmoqda (%s)...", config.LLM_PROVIDER)

    max_chars = 12000
    if len(source_text) > max_chars:
        source_text = source_text[:max_chars] + "\n\n[...matn qisqartirildi]"

    user_prompt = f"Quyidagi matnni o'zbek tilida post formatida yozing:\n\n{source_text}"

    try:
        if config.LLM_PROVIDER == "openai":
            response = llm_client.chat.completions.create(
                model="gpt-4o",
                messages=[
                    {"role": "system", "content": SUMMARIZE_SYSTEM_PROMPT},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=0.7,
            )
            return response.choices[0].message.content

        elif config.LLM_PROVIDER == "gemini":
            model = genai.GenerativeModel(
                model_name="gemini-1.5-pro",
                system_instruction=SUMMARIZE_SYSTEM_PROMPT,
            )
            response = model.generate_content(
                user_prompt,
                generation_config={"temperature": 0.7},
            )
            return response.text

    except Exception as e:
        logger.error("LLM xatolik: %s", e)
        sys.exit(1)


def publish_to_telegram(summary: str) -> int:
    import requests

    logger.info("Telegram kanalga post qilinmoqda...")

    url = f"https://api.telegram.org/bot{config.TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": config.TELEGRAM_CHANNEL_ID,
        "text": summary,
        "parse_mode": "Markdown",
    }

    resp = requests.post(url, json=payload)
    if resp.status_code != 200:
        payload["parse_mode"] = None
        resp = requests.post(url, json=payload)

    if resp.status_code != 200:
        logger.error("Telegram xatolik: %s", resp.text)
        sys.exit(1)

    message_id = resp.json()["result"]["message_id"]
    logger.info("Post yuborildi. Message ID: %d", message_id)
    return message_id


def save_to_database(message_id: int, original_url: str, summary: str):
    logger.info("Ma'lumotlar bazasiga saqlanmoqda...")

    embedding = database.generate_embedding(summary)
    title = summary[:80].split("\n")[0]

    conn = database.get_db_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """INSERT INTO posts (post_id, original_url, title, uzbek_summary, embedding)
                   VALUES (%s, %s, %s, %s, %s)
                   ON CONFLICT (post_id) DO NOTHING;""",
                (message_id, original_url, title, summary, embedding),
            )
        conn.commit()
        logger.info("DB'ga saqlandi.")
    except Exception as e:
        logger.error("DB xatolik: %s", e)
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(
        description="YouTube, Instagram yoki matnni o'zbek tilida summarize qilish va Telegram kanalga post qilish"
    )
    parser.add_argument("url", nargs="?", help="YouTube yoki Instagram URL")
    parser.add_argument("--file", "-f", help="Matnli fayl yo'li (kitob, maqola)")
    parser.add_argument("--text", "-t", help="To'g'ridan-to'g'ri matn kiritish")
    parser.add_argument("--no-publish", action="store_true", help="Faqat summarize, Telegramga yubormaslik")
    parser.add_argument("--dry-run", action="store_true", help="Faqat chop etish, hech narsa saqlamaslik")
    args = parser.parse_args()

    if not args.url and not args.file and not args.text:
        parser.print_help()
        sys.exit(1)

    original_url = args.url or args.file or "direct-text"

    if args.file:
        source_text = read_file_content(args.file)
    elif args.text:
        source_text = args.text
    elif args.url:
        source_type = detect_source_type(args.url)
        if source_type == "youtube":
            source_text = extract_youtube_transcript(args.url)
        elif source_type == "instagram":
            source_text = extract_instagram_content(args.url)
        else:
            logger.error("Noma'lum URL turi: %s", args.url)
            sys.exit(1)
    else:
        parser.print_help()
        sys.exit(1)

    summary = summarize_text(source_text)

    print("\n" + "=" * 60)
    print("SUMMARIZE NATIJASI:")
    print("=" * 60)
    print(summary)
    print("=" * 60 + "\n")

    if args.dry_run:
        logger.info("Dry run rejimi — hech narsa saqlanmadi.")
        return

    if not args.no_publish:
        message_id = publish_to_telegram(summary)
        save_to_database(message_id, original_url, summary)
    else:
        logger.info("--no-publish rejimi — post yuborilmadi.")


if __name__ == "__main__":
    main()
