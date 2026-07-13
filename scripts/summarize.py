#!/usr/bin/env python3
"""
CLI tool to summarize YouTube videos, Instagram posts/reels, Telegram posts,
or text files, then publish the Uzbek summary to the Telegram channel.

Usage:
    python3 scripts/summarize.py <youtube_url>
    python3 scripts/summarize.py <instagram_url>
    python3 scripts/summarize.py <telegram_post_url>
    python3 scripts/summarize.py --file book_chapter.txt
    python3 scripts/summarize.py --text "Paste raw text here"

Options:
    --no-publish    Summarize only, don't post to Telegram
    --dry-run       Print the summary without publishing or saving to DB
"""

import argparse
import logging
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent))

import bot.pipeline as pipeline

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)


def main():
    parser = argparse.ArgumentParser(
        description="YouTube, Instagram, Telegram yoki matnni o'zbek tilida summarize qilish"
    )
    parser.add_argument("url", nargs="?", help="YouTube, Instagram yoki Telegram post URL")
    parser.add_argument("--file", "-f", help="Matnli fayl yo'li (kitob, maqola)")
    parser.add_argument("--text", "-t", help="To'g'ridan-to'g'ri matn kiritish")
    parser.add_argument("--no-publish", action="store_true", help="Faqat summarize, Telegramga yubormaslik")
    parser.add_argument("--dry-run", action="store_true", help="Faqat chop etish, hech narsa saqlamaslik")
    args = parser.parse_args()

    if not args.url and not args.file and not args.text:
        parser.print_help()
        sys.exit(1)

    if args.file:
        path = Path(args.file)
        if not path.exists():
            logger.error("Fayl topilmadi: %s", args.file)
            sys.exit(1)
        source_text = path.read_text(encoding="utf-8")
        original_url = args.file
    elif args.text:
        source_text = args.text
        original_url = "direct-text"
    else:
        source_text = args.url
        original_url = args.url

    try:
        content, original_url = pipeline.extract_content(source_text)
        summary = pipeline.summarize(content)
    except Exception as e:
        logger.error("Xatolik: %s", e)
        sys.exit(1)

    print("\n" + "=" * 60)
    print("SUMMARIZE NATIJASI:")
    print("=" * 60)
    print(summary)
    print("=" * 60 + "\n")

    if args.dry_run:
        logger.info("Dry run rejimi — hech narsa saqlanmadi.")
        return

    if not args.no_publish:
        try:
            message_id = pipeline.publish_to_channel(summary)
            pipeline.save_post(message_id, original_url, summary)
        except Exception as e:
            logger.error("Publish xatolik: %s", e)
            sys.exit(1)
    else:
        logger.info("--no-publish rejimi — post yuborilmadi.")


if __name__ == "__main__":
    main()
