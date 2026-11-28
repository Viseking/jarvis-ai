"""Central paths and environment configuration for Jarvis."""

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
ASSETS_DIR = BASE_DIR / "assets"

PASSWORD_FILE = DATA_DIR / "password.txt"
TASKS_FILE = DATA_DIR / "tasks.txt"
REMEMBER_FILE = DATA_DIR / "Remember.txt"
ALARM_FILE = DATA_DIR / "Alarmtext.txt"
FOCUS_FILE = DATA_DIR / "focus.txt"
SCREENSHOT_FILE = DATA_DIR / "screenshot.jpg"

INTRO_GIF = ASSETS_DIR / "ironsnap2.gif"
STARTUP_SOUND = ASSETS_DIR / "Startup2.mp3"
NOTIFICATION_SOUND = ASSETS_DIR / "notification.mp3"
ALARM_SOUND = ASSETS_DIR / "music.mp3"

HOSTS_PATH = Path(r"C:\Windows\System32\drivers\etc\hosts")
BLOCKED_SITES = (
    "www.facebook.com",
    "facebook.com",
    "www.instagram.com",
    "instagram.com",
    "www.youtube.com",
    "youtube.com",
)

DEFAULT_CITY = os.getenv("JARVIS_CITY", "Dhule")
NEWS_API_KEY = os.getenv("NEWS_API_KEY", "")
WOLFRAM_APP_ID = os.getenv("WOLFRAM_APP_ID", "")
REQUEST_HEADERS = {"User-Agent": "JarvisAssistant/2.0 (Windows)"}

