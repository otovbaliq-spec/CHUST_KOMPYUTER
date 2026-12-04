"""Sozlamalar.

Qiymat olish tartibi (yuqoridagisi ustun):
  1) muhit o'zgaruvchilari (Railway -> Variables, docker env, systemd)
  2) .env fayli (lokal ishlatish uchun)
  3) pastdagi _DEFAULTS — env.txt dagi qiymatlar kod ichida; .env / Variables
     bo'lmasa ham dastur ishga tushaveradi (Railway'dagi "to'ldirilmagan" xatosi shundan edi).

⚠️ _DEFAULTS ichida maxfiy kalitlar bor. Repozitoriyni FAQAT PRIVATE qiling.
"""
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

_DEFAULTS = {
    # https://my.telegram.org -> API development tools
    "API_ID": "35734932",
    "API_HASH": "af644a084e4e3047a583f8b96f42c8ce",
    # @BotFather dan olingan token
    "BOT_TOKEN": "9130072175:AAG4C5JcsChLDHEz05RLAWu73b369NGoKrI",
    # Admin Telegram ID lari, vergul bilan: 111111,222222
    "ADMIN_IDS": "7740552653",
    # `python login.py` (TELEFON RAQAM bilan) bergan uzun satrni shu yerga qo'ying.
    # Eski satr BOT sessiyasi edi, shuning uchun olib tashlandi.
    "SESSION_STRING": "",
    # Ma'lumotlar bazasi papkasi
    "DATA_DIR": "data",
}


def _get(name: str) -> str:
    value = (os.getenv(name) or "").strip()
    return value or _DEFAULTS.get(name, "").strip()


def _int(name: str) -> int:
    raw = _get(name)
    try:
        return int(raw)
    except ValueError:
        raise SystemExit(f"❌ {name} butun son bo'lishi kerak, hozir: {raw!r}")


API_ID = _int("API_ID")
API_HASH = _get("API_HASH")
BOT_TOKEN = _get("BOT_TOKEN")
SESSION_STRING = _get("SESSION_STRING")

try:
    ADMIN_IDS = {int(x) for x in _get("ADMIN_IDS").replace(" ", "").split(",") if x}
except ValueError:
    raise SystemExit("❌ ADMIN_IDS faqat raqamlardan iborat bo'lishi kerak (vergul bilan ajratiladi)")

if not (API_HASH and BOT_TOKEN and ADMIN_IDS):
    raise SystemExit("❌ API_HASH, BOT_TOKEN va ADMIN_IDS to'ldirilmagan")

# Railway Volume ulangan bo'lsa, baza shu yerda saqlanadi (redeploy da o'chib ketmaydi)
DATA_DIR = Path(os.getenv("DATA_DIR") or os.getenv("RAILWAY_VOLUME_MOUNT_PATH") or _DEFAULTS["DATA_DIR"])
DATA_DIR.mkdir(parents=True, exist_ok=True)
