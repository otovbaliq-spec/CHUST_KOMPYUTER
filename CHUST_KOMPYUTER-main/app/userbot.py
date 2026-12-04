import asyncio
import logging
import re

from aiogram.exceptions import TelegramRetryAfter
from aiogram.types import BufferedInputFile, LinkPreviewOptions
from telethon import events
from telethon.tl.functions.channels import JoinChannelRequest
from telethon.tl.functions.messages import CheckChatInviteRequest, ImportChatInviteRequest
from telethon.tl.types import Channel, ChatInviteAlready, PeerChannel

from . import db
from .clients import bot, ub
from .parser import build_diff, build_post, parse

log = logging.getLogger("userbot")
_lock = asyncio.Lock()


# ---------------- havola / ID / username ni aniqlash ----------------
def parse_ref(text: str) -> tuple[str, str | int]:
    t = text.strip()
    m = re.search(r"(?:t|telegram)\.me/(?:\+|joinchat/)([\w-]+)", t)
    if m:
        return "invite", m.group(1)
    m = re.search(r"(?:t|telegram)\.me/c/(\d+)", t)
    if m:
        return "id", int(f"-100{m.group(1)}")
    m = re.search(r"(?:t|telegram)\.me/([A-Za-z]\w{3,})", t)
    if m:
        return "username", m.group(1)
    t = t.lstrip("@")
    if re.fullmatch(r"-?\d+", t):
        n = int(t)
        return "id", (n if n < 0 else int(f"-100{n}"))
    if re.fullmatch(r"[A-Za-z]\w{3,}", t):
        return "username", t
    raise ValueError("Havola, @username yoki ID noto'g'ri")


async def resolve_chat(text: str, join: bool = True):
    """Userbot orqali guruh/kanal entity sini topadi (kerak bo'lsa a'zo bo'ladi)."""
    kind, val = parse_ref(text)
    if kind == "invite":
        info = await ub(CheckChatInviteRequest(val))
        if isinstance(info, ChatInviteAlready):
            return info.chat
        res = await ub(ImportChatInviteRequest(val))
        return res.chats[0]

    if kind == "id":
        s = str(val)
        peer = PeerChannel(int(s[4:])) if s.startswith("-100") else val
        ent = await ub.get_entity(peer)
    else:
        ent = await ub.get_entity(val)

    if join and isinstance(ent, Channel):
        try:
            await ub(JoinChannelRequest(ent))
        except Exception as e:  # allaqachon a'zo yoki ruxsat yo'q
            log.debug("join: %s", e)
    return ent


def post_link(chat_entity, msg_id: int) -> str:
    from telethon import utils

    username = getattr(chat_entity, "username", None)
    if username:
        return f"https://t.me/{username}/{msg_id}"
    pid = str(utils.get_peer_id(chat_entity))
    if pid.startswith("-100"):
        return f"https://t.me/c/{pid[4:]}/{msg_id}"
    return "-"


# ---------------- yuborish yordamchilari ----------------
async def _retry(fn, *args, **kwargs):
    for _ in range(3):
        try:
            return await fn(*args, **kwargs)
        except TelegramRetryAfter as e:
            await asyncio.sleep(e.retry_after + 1)
    return await fn(*args, **kwargs)


async def _send_with_photo(chat_id: int, photo: bytes | None, text: str):
    text = text[:4096]
    if photo:
        f = BufferedInputFile(photo, filename="pc.jpg")
        if len(text) <= 1024:
            await _retry(bot.send_photo, chat_id, f, caption=text)
            return
        await _retry(bot.send_photo, chat_id, f)
    await _retry(
        bot.send_message, chat_id, text,
        link_preview_options=LinkPreviewOptions(is_disabled=True),
    )


async def _notify_log(text: str):
    logs = db.list_chats("log")
    if logs:
        try:
            await _retry(
                bot.send_message, logs[0][0], text[:4000],
                link_preview_options=LinkPreviewOptions(is_disabled=True),
            )
        except Exception:
            log.exception("log guruhiga yuborib bo'lmadi")


# ---------------- asosiy qayta ishlash ----------------
async def process(chat_id: int, msgs: list):
    async with _lock:  # raqamlash (#1, #2...) tartibli bo'lishi uchun
        try:
            await _process(chat_id, msgs)
        except Exception as e:
            log.exception("process xatosi")
            await _notify_log(f"⚠️ Xato: {type(e).__name__}: {e}")


async def _process(chat_id: int, msgs: list):
    dst = db.list_chats("dst")
    if not dst:
        return
    text = next((m.text for m in msgs if m.text), "")
    if not text:
        return
    first = msgs[0]
    if db.post_exists(chat_id, first.id):
        return

    src_chat = await first.get_chat()
    link = post_link(src_chat, first.id)

    markup = float(db.get_setting("markup", "0") or 0)
    parsed = parse(text, markup)
    if parsed is None:
        await _notify_log(f"⚠️ Narx topilmadi, o'tkazib yuborildi\n📎 {link}\n\n{text[:3000]}")
        return

    num = db.last_number() + 1
    new_text = build_post(
        num, parsed.specs, parsed.new_price,
        db.get_setting("phone"), db.get_setting("link"),
    )

    photo = None
    pm = next((m for m in msgs if m.photo), None)
    if pm:
        photo = await ub.download_media(pm, file=bytes)

    await _send_with_photo(dst[0][0], photo, new_text)
    db.save_post(num, chat_id, first.id, parsed.old_price, parsed.new_price)

    logs = db.list_chats("log")
    if logs:
        try:
            if photo:
                await _retry(
                    bot.send_photo, logs[0][0],
                    BufferedInputFile(photo, filename="pc.jpg"), caption=f"#{num} 📥 → 📤",
                )
            await _notify_log(build_diff(num, link, text, new_text, parsed))
        except Exception:
            log.exception("farq guruhiga yuborib bo'lmadi")


# ---------------- Telethon hodisalari ----------------
@ub.on(events.NewMessage(incoming=True))
async def on_new(e):
    if e.grouped_id or not db.is_source(e.chat_id):
        return
    await process(e.chat_id, [e.message])


@ub.on(events.Album)
async def on_album(e):
    if not db.is_source(e.chat_id):
        return
    await process(e.chat_id, list(e.messages))
