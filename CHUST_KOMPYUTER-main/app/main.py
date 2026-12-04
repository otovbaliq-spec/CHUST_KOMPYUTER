import asyncio
import logging
import sys

from . import admin_bot, userbot  # noqa: F401  (handlerlarni ro'yxatdan o'tkazadi)
from .clients import bot, dp, ub
from .config import SESSION_STRING

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
log = logging.getLogger("main")


async def main():
    log.info("Versiya v3: bot-sessiya tekshiruvi yoqilgan")  # Railway logida shu qator bo'lsa, yangi kod ishlayapti
    if SESSION_STRING:
        # serverda telefon/kod so'ramaydi: sessiya yaroqsiz bo'lsa aniq xabar bilan to'xtaydi
        await ub.connect()
    elif sys.stdin.isatty():
        await ub.start()  # lokal ishga tushirishda telefon raqam va kod so'raydi
    else:
        raise SystemExit("❌ SESSION_STRING yo'q. Kompyuteringizda `python login.py` ni ishga tushirib, chiqqan qatorni qo'ying.")
    if not await ub.is_user_authorized():
        raise SystemExit("❌ SESSION_STRING yaroqsiz yoki bekor qilingan. `python login.py` bilan yangisini oling.")

    me = await ub.get_me()
    if me.bot:
        raise SystemExit(
            "❌ SESSION_STRING BOT akkauntiga tegishli (login paytida bot token kiritilgan). "
            "Userbot uchun oddiy Telegram akkaunt kerak: `python login.py` da TELEFON RAQAM bilan kiring."
        )
    await ub.get_dialogs()  # guruh/kanal ID lari keshga tushadi

    bot_me = await bot.get_me()
    log.info("Userbot: %s (%s) | Bot: @%s", me.first_name, me.id, bot_me.username)

    dp.include_router(admin_bot.router)
    await bot.delete_webhook(drop_pending_updates=True)

    tasks = [
        asyncio.create_task(dp.start_polling(bot, handle_signals=False)),
        asyncio.create_task(ub.run_until_disconnected()),
    ]
    done, pending = await asyncio.wait(tasks, return_when=asyncio.FIRST_EXCEPTION)
    for t in pending:
        t.cancel()
    for t in done:
        t.result()  # xatoni ko'tarib, konteyner/systemd qayta ishga tushirishi uchun


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
