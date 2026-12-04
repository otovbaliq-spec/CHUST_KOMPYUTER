"""Bir marta ishga tushiring: userbot akkaunti uchun SESSION_STRING yaratadi."""
import asyncio

from telethon import TelegramClient
from telethon.sessions import StringSession

from app.config import API_HASH, API_ID


async def main():
    async with TelegramClient(StringSession(), API_ID, API_HASH) as client:
        print("\n=== SESSION_STRING (app/config.py dagi _DEFAULTS ga yoki Railway Variables ga qo'ying) ===\n")
        print(client.session.save())


asyncio.run(main())
