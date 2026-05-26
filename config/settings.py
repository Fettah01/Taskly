"""
config/settings.py — Centralized configuration loaded from .env
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env from project root
# Get the absolute path to config directory, then go up one level to project root
config_dir = Path(__file__).resolve().parent
project_root = config_dir.parent
env_path = project_root / ".env"

# Load .env file if it exists (it may not exist in CI environments)
if env_path.exists():
    load_dotenv(dotenv_path=str(env_path), override=True)

# ── Telegram
TELEGRAM_BOT_TOKEN: str = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()

# ── Google Gemini
GEMINI_API_KEY: str  = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL: str    = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip()

# ── Database
DATABASE_PATH: str   = os.getenv("DATABASE_PATH", "data/taskbot.db").strip()

# ── Scheduler
DEFAULT_TIMEZONE: str = os.getenv("DEFAULT_TIMEZONE", "Asia/Tashkent").strip()
DAILY_SUMMARY_HOUR: int = int(os.getenv("DAILY_SUMMARY_HOUR", "9"))