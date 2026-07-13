import logging
import re

import bot.config as config
import bot.database as database

logger = logging.getLogger(__name__)

if config.LLM_PROVIDER == "openai":
    from openai import OpenAI
    llm_client = OpenAI(api_key=config.OPENAI_API_KEY)
elif config.LLM_PROVIDER == "gemini":
    import google.generativeai as genai
    genai.configure(api_key=config.GEMINI_API_KEY)

SUMMARIZE_PROMPT = """Siz "Startup Things AI" / "21-Asr Mentori" ismli, O'zbekistonda yashaydigan tajribali texnologik mentorsiz.

Vazifangiz: Berilgan matnni (video transkript, kitob parchasi, maqola, post) o'zbek tilida qisqa, kuchli, amaliy post shaklida yozish.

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


def detect_source_type(text: str) -> str:
    if re.search(r"https?://(www\.)?(youtube\.com|youtu\.be)/", text):
        return "youtube"
    if re.search(r"https?://(www\.)?(instagram\.com|instagr\.am)/", text):
        return "instagram"
    if re.search(r"https?://(t\.me|telegram\.me)/", text):
        return "telegram"
    if re.search(r"https?://", text):
        return "url"
    return "text"


def extract_url(text: str) -> str:
    match = re.search(r"https?://\S+", text)
    return match.group(0) if match else text


def extract_youtube(url: str) -> str:
    from youtube_transcript_api import YouTubeTranscriptApi

    video_id = None
    for pattern in [r"(?:v=|youtu\.be/)([a-zA-Z0-9_-]{11})", r"(?:shorts/)([a-zA-Z0-9_-]{11})"]:
        match = re.search(pattern, url)
        if match:
            video_id = match.group(1)
            break

    if not video_id:
        raise ValueError(f"YouTube video ID aniqlanmadi: {url}")

    logger.info("YouTube transcript yuklanmoqda: %s", video_id)
    transcript_list = YouTubeTranscriptApi.list_transcripts(video_id)

    try:
        transcript = transcript_list.find_transcript(["en", "uz", "ru"])
    except Exception:
        transcript = transcript_list.find_generated_transcript(["en", "uz", "ru"])

    entries = transcript.fetch()
    text = " ".join(entry.text for entry in entries)
    logger.info("YouTube transcript: %d belgi", len(text))
    return text


def extract_instagram(url: str) -> str:
    import instaloader

    shortcode = None
    match = re.search(r"/(p|reel|reels)/([A-Za-z0-9_-]+)", url)
    if match:
        shortcode = match.group(2)

    if not shortcode:
        raise ValueError(f"Instagram shortcode aniqlanmadi: {url}")

    logger.info("Instagram kontent yuklanmoqda: %s", shortcode)
    loader = instaloader.Instaloader(
        download_pictures=False, download_videos=False,
        download_video_thumbnails=False, download_comments=False,
        save_metadata=False,
    )

    post = instaloader.Post.from_shortcode(loader.context, shortcode)
    parts = []
    if post.caption:
        parts.append(post.caption)
    if post.accessibility_caption:
        parts.append(f"[Rasm tavsifi: {post.accessibility_caption}]")
    if not parts:
        parts.append(f"Instagram post by @{post.owner_username}, {post.likes} likes")

    text = "\n\n".join(parts)
    logger.info("Instagram kontent: %d belgi", len(text))
    return text


def extract_telegram_link(url: str) -> str:
    import requests

    match = re.search(r"t\.me/([^/]+)/(\d+)", url)
    if not match:
        raise ValueError(f"Telegram post URL aniqlanmadi: {url}")

    channel, msg_id = match.group(1), match.group(2)
    embed_url = f"https://t.me/{channel}/{msg_id}?embed=1&mode=tme"
    logger.info("Telegram post yuklanmoqda: %s/%s", channel, msg_id)

    resp = requests.get(embed_url, timeout=15)
    resp.raise_for_status()

    text_match = re.search(
        r'<div class="tgme_widget_message_text[^"]*"[^>]*>(.*?)</div>',
        resp.text, re.DOTALL
    )
    if not text_match:
        raise ValueError("Telegram post matni topilmadi")

    raw_html = text_match.group(1)
    clean = re.sub(r"<br\s*/?>", "\n", raw_html)
    clean = re.sub(r"<[^>]+>", "", clean)
    clean = clean.strip()

    logger.info("Telegram post: %d belgi", len(clean))
    return clean


def extract_content(source_text: str) -> tuple[str, str]:
    """Returns (extracted_text, original_url)."""
    source_type = detect_source_type(source_text)
    url = extract_url(source_text)

    if source_type == "youtube":
        return extract_youtube(url), url
    elif source_type == "instagram":
        return extract_instagram(url), url
    elif source_type == "telegram":
        return extract_telegram_link(url), url
    else:
        return source_text, "direct-text"


def summarize(source_text: str) -> str:
    max_chars = 12000
    if len(source_text) > max_chars:
        source_text = source_text[:max_chars] + "\n\n[...matn qisqartirildi]"

    user_prompt = f"Quyidagi matnni o'zbek tilida post formatida yozing:\n\n{source_text}"

    if config.LLM_PROVIDER == "openai":
        response = llm_client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": SUMMARIZE_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.7,
        )
        return response.choices[0].message.content

    elif config.LLM_PROVIDER == "gemini":
        model = genai.GenerativeModel(
            model_name="gemini-1.5-pro",
            system_instruction=SUMMARIZE_PROMPT,
        )
        response = model.generate_content(
            user_prompt,
            generation_config={"temperature": 0.7},
        )
        return response.text

    raise ValueError(f"Noma'lum LLM provider: {config.LLM_PROVIDER}")


def publish_to_channel(summary: str) -> int:
    import requests

    url = f"https://api.telegram.org/bot{config.TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": config.TELEGRAM_CHANNEL_ID,
        "text": summary,
        "parse_mode": "Markdown",
    }

    resp = requests.post(url, json=payload, timeout=30)
    if resp.status_code != 200:
        payload.pop("parse_mode")
        resp = requests.post(url, json=payload, timeout=30)

    if resp.status_code != 200:
        raise RuntimeError(f"Telegram xatolik: {resp.text}")

    message_id = resp.json()["result"]["message_id"]
    logger.info("Kanalga post yuborildi. Message ID: %d", message_id)
    return message_id


def save_post(message_id: int, original_url: str, summary: str):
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
        logger.info("DB'ga saqlandi: post_id=%d", message_id)
    except Exception as e:
        logger.error("DB saqlashda xatolik: %s", e)
    finally:
        conn.close()


def process_and_publish(source_text: str) -> str:
    """Full pipeline: extract -> summarize -> publish -> save. Returns the summary."""
    content, original_url = extract_content(source_text)
    summary = summarize(content)
    message_id = publish_to_channel(summary)
    save_post(message_id, original_url, summary)
    return summary
