import os
import json
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Determine project base directory
BASE_DIR = Path(__file__).resolve().parent.parent

# Load config.json mapping
config_path = BASE_DIR / "config.json"
if config_path.exists():
    with open(config_path, "r", encoding="utf-8") as f:
        STATIC_CONFIG = json.load(f)
else:
    STATIC_CONFIG = {
        "affiliate_links": {},
        "sponsorship_settings": {
            "default_sponsor_text": "",
            "inject_probability": 0.0
        },
        "disclaimer_text": ""
    }

# 1. Telegram Configurations
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHANNEL_ID = os.getenv("TELEGRAM_CHANNEL_ID")
TELEGRAM_GROUP_ID = os.getenv("TELEGRAM_GROUP_ID")

# Helper to parse authorized admins list
admin_ids_raw = os.getenv("AUTHORIZED_ADMIN_IDS", "")
AUTHORIZED_ADMIN_IDS = [
    int(x.strip()) for x in admin_ids_raw.split(",") if x.strip().isdigit()
]

# 2. LLM Provider settings
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "openai").lower()
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

# 3. Database connection parameters
DB_HOST = os.getenv("DB_HOST")
DB_PORT = int(os.getenv("DB_PORT", "5432"))
DB_NAME = os.getenv("DB_NAME", "postgres")
DB_USER = os.getenv("DB_USER", "postgres")
DB_PASSWORD = os.getenv("DB_PASSWORD")

# 4. Anti-spam thresholds
RATE_LIMIT_MAX_REQUESTS = int(os.getenv("RATE_LIMIT_MAX_REQUESTS", "5"))
RATE_LIMIT_WINDOW_SECONDS = int(os.getenv("RATE_LIMIT_WINDOW_SECONDS", "60"))

# Validate critical fields
def validate_config():
    missing = []
    if not TELEGRAM_BOT_TOKEN:
        missing.append("TELEGRAM_BOT_TOKEN")
    if not DB_HOST or not DB_PASSWORD:
        missing.append("DB_HOST and DB_PASSWORD (Database connection values)")
    if LLM_PROVIDER == "openai" and not OPENAI_API_KEY:
        missing.append("OPENAI_API_KEY")
    elif LLM_PROVIDER == "gemini" and not GEMINI_API_KEY:
        missing.append("GEMINI_API_KEY")
        
    if missing:
        raise ValueError(f"Configuration validation failed. Missing environmental variables: {', '.join(missing)}")

# Run validation on import
validate_config()
import logging
logging.getLogger(__name__).info("Configuration successfully loaded and validated.")
