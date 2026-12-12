import os

from dotenv import load_dotenv

load_dotenv()

# Токен бота від @BotFather. На Railway змінна має називатися TOKEN.
BOT_TOKEN = (os.getenv("TOKEN") or os.getenv("BOT_TOKEN") or "").strip()

# Telegram ID адміністратора (твій особистий ID).
try:
    ADMIN_ID = int(os.getenv("ADMIN_ID", "0") or 0)
except ValueError:
    ADMIN_ID = 0

# ID тестової групи: число -100... або @username.
_group_raw = (os.getenv("GROUP_CHAT_ID") or os.getenv("GROUP_CHAT") or "").strip()
if _group_raw.lstrip("-").isdigit():
    GROUP_CHAT_ID = int(_group_raw)
else:
    GROUP_CHAT_ID = _group_raw  # @username або порожньо

# SQLite. На Railway обов'язково шлях на Volume, напр. /data/baraholka.db
DB_PATH = os.getenv("DB_PATH", "baraholka.db")

# Скільки секунд не повторювати кнопку-підказку в одній гілці.
PROMPT_COOLDOWN = int(os.getenv("PROMPT_COOLDOWN", "120") or 120)

MAX_PHOTOS = int(os.getenv("MAX_PHOTOS", "10") or 10)
AD_TTL_DAYS = int(os.getenv("AD_TTL_DAYS", "30") or 30)

# Тестовий режим: поки що просто пише у логи, яку групу використовує.
TEST_MODE = os.getenv("TEST_MODE", "1") == "1"

CODE_VERSION = "v2-stage1"
