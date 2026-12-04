"""Userbot uchun SESSION_STRING yaratadi (bir marta, o'z kompyuteringizda).

⚠️ Faqat TELEFON RAQAM bilan kiring. Bot token kiritsangiz, sessiya bot akkauntiniki bo'ladi
va userbot ishlamaydi (BotMethodInvalidError).
"""
import asyncio

from telethon import TelegramClient
from telethon.errors import PhoneCodeExpiredError, PhoneCodeInvalidError, SessionPasswordNeededError
from telethon.sessions import StringSession

from app.config import API_HASH, API_ID


async def main():
    client = TelegramClient(StringSession(), API_ID, API_HASH)
    await client.connect()

    phone = input("Telefon raqam (masalan +998901234567): ").strip().replace(" ", "")
    if ":" in phone or not phone.lstrip("+").isdigit():
        raise SystemExit("❌ Bu telefon raqam emas (bot token bo'lishi mumkin). Userbot uchun akkauntingiz RAQAMI kerak.")

    await client.send_code_request(phone)
    code = input("Telegram ilovasiga kelgan kod: ").strip().replace(" ", "").replace("-", "")
    try:
        await client.sign_in(phone, code)
    except SessionPasswordNeededError:
        await client.sign_in(password=input("2 bosqichli tekshiruv paroli: "))
    except (PhoneCodeInvalidError, PhoneCodeExpiredError):
        raise SystemExit("❌ Kod noto'g'ri yoki eskirgan. Qaytadan urinib ko'ring.")

    me = await client.get_me()
    if me.bot:
        raise SystemExit("❌ Bu bot akkaunti. Oddiy foydalanuvchi akkaunti bilan kiring.")

    print(f"\n✅ Kirildi: {me.first_name} (id={me.id})")
    print("\n=== SESSION_STRING (hech kimga bermang!) ===\n")
    print(client.session.save())
    await client.disconnect()


asyncio.run(main())
