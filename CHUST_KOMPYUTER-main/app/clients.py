from aiogram import Bot, Dispatcher
from telethon import TelegramClient
from telethon.sessions import StringSession

from .config import API_HASH, API_ID, BOT_TOKEN, DATA_DIR, SESSION_STRING

bot = Bot(BOT_TOKEN)
dp = Dispatcher()

# SESSION_STRING bo'lsa serverda interaktiv kirish talab qilinmaydi
ub = TelegramClient(
    StringSession(SESSION_STRING) if SESSION_STRING else str(DATA_DIR / "userbot"),
    API_ID,
    API_HASH,
)
