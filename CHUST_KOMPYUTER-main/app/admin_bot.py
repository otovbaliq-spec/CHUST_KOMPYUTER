import logging

from aiogram import F, Router
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import Command, CommandStart
from aiogram.types import (CallbackQuery, InlineKeyboardButton,
                           InlineKeyboardMarkup, Message)
from telethon import utils
from telethon.tl.types import User

from . import db
from .clients import bot
from .config import ADMIN_IDS
from .userbot import parse_ref, resolve_chat

log = logging.getLogger("admin_bot")

router = Router()
router.message.filter(F.from_user.id.in_(ADMIN_IDS), F.chat.type == "private")
router.callback_query.filter(F.from_user.id.in_(ADMIN_IDS))

# admin hozir nima kiritayotganini eslab turadi: "src" | "dst" | "log" | "p:markup" | ...
state: dict[int, str] = {}


def b(text: str, data: str) -> InlineKeyboardButton:
    return InlineKeyboardButton(text=text, callback_data=data)


def kb(rows) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=rows)


BACK = [b("⬅️ Orqaga", "menu:main")]
CHAT_NAMES = {"dst": "📤 Yuboruvchi kanal", "log": "🕵️ Farq (oldin/keyin) guruhi"}


# ---------------- menyular ----------------
def main_menu():
    return "🏠 Asosiy menyu:", kb([
        [b("1️⃣ Baza guruh/kanallar (manba)", "menu:src")],
        [b("2️⃣ Yuboruvchi kanal", "menu:dst")],
        [b("3️⃣ Farq (oldin/keyin) guruhi", "menu:log")],
        [b("4️⃣ Narx / telefon / havola", "menu:price")],
    ])


def src_menu():
    items = db.list_chats("src")
    rows = [[b(f"🗑 {t}"[:60], f"src:del:{i}")] for i, t in items]
    rows += [[b("➕ Qo'shish", "src:add")], BACK]
    return f"📥 Manba guruh/kanallar: {len(items)} ta\n(o'chirish uchun nomini bosing)", kb(rows)


def chat_menu(kind: str):
    cur = db.list_chats(kind)
    title = cur[0][1] if cur else "belgilanmagan"
    return f"{CHAT_NAMES[kind]}: {title}", kb([[b("✏️ O'zgartirish", f"set:{kind}")], BACK])


def price_menu():
    return (
        "💵 Qo'shiladigan summa: ${}\n📞 Telefon: {}\n🔗 Havola: {}".format(
            db.get_setting("markup", "0"), db.get_setting("phone", "-"), db.get_setting("link", "-")
        ),
        kb([
            [b("💵 Summani o'zgartirish", "p:markup")],
            [b("📞 Telefonni o'zgartirish", "p:phone")],
            [b("🔗 Havolani o'zgartirish", "p:link")],
            BACK,
        ]),
    )


PROMPTS = {
    "src": "Manba guruh/kanal havolasi yoki ID sini yuboring (yoki undan xabar forward qiling).\n"
           "Userbot u yerga o'zi qo'shiladi (ochiq yoki taklif havolasi bo'lsa).",
    "dst": "Yuboruvchi kanal havolasi yoki ID sini yuboring (yoki undan xabar forward qiling).\n"
           "⚠️ Bot u yerda ADMIN bo'lishi kerak.",
    "log": "Farq guruhi havolasi yoki ID sini yuboring (yoki undan xabar forward qiling).\n"
           "⚠️ Bot u yerda ADMIN bo'lishi kerak.",
    "p:markup": "Qo'shiladigan summani yuboring (faqat raqam, masalan: 50):",
    "p:phone": "Telefon raqamni yuboring (masalan: +998 90 123 45 67):",
    "p:link": "Telegram havolani yuboring (masalan: https://t.me/username):",
}


async def edit(message: Message, text: str, markup: InlineKeyboardMarkup):
    try:
        await message.edit_text(text, reply_markup=markup)
    except TelegramBadRequest as e:
        if "not modified" not in str(e):
            raise


# ---------------- buyruqlar ----------------
@router.message(CommandStart())
async def start(m: Message):
    state.pop(m.from_user.id, None)
    text, markup = main_menu()
    await m.answer(text, reply_markup=markup)


@router.message(Command("cancel"))
async def cancel(m: Message):
    state.pop(m.from_user.id, None)
    text, markup = main_menu()
    await m.answer("Bekor qilindi.\n\n" + text, reply_markup=markup)


# ---------------- tugmalar ----------------
@router.callback_query()
async def on_cb(c: CallbackQuery):
    d = c.data or ""
    uid = c.from_user.id
    state.pop(uid, None)

    if d == "menu:main":
        text, markup = main_menu()
    elif d == "menu:src":
        text, markup = src_menu()
    elif d == "src:add":
        state[uid] = "src"
        text, markup = PROMPTS["src"], kb([BACK])
    elif d.startswith("src:del:"):
        db.remove_chat("src", int(d.split(":")[2]))
        text, markup = src_menu()
    elif d in ("menu:dst", "menu:log"):
        text, markup = chat_menu(d[5:])
    elif d in ("set:dst", "set:log"):
        state[uid] = d[4:]
        text, markup = PROMPTS[d[4:]], kb([BACK])
    elif d == "menu:price":
        text, markup = price_menu()
    elif d in ("p:markup", "p:phone", "p:link"):
        state[uid] = d
        text, markup = PROMPTS[d], kb([BACK])
    else:
        await c.answer()
        return

    await edit(c.message, text, markup)
    await c.answer()


# ---------------- matn / forward kiritish ----------------
async def bot_chat_from_input(raw: str, fwd_chat_id: int | None):
    """dst/log uchun: bot ko'ra oladigan chatni topadi."""
    if fwd_chat_id:
        return await bot.get_chat(fwd_chat_id)
    kind, val = parse_ref(raw)
    if kind == "invite":  # yopiq havola: userbot orqali ID ni olamiz
        ent = await resolve_chat(raw, join=True)
        return await bot.get_chat(utils.get_peer_id(ent))
    if kind == "id":
        return await bot.get_chat(val)
    return await bot.get_chat(f"@{val}")


async def ensure_bot_admin(chat_id: int) -> bool:
    me = await bot.get_me()
    member = await bot.get_chat_member(chat_id, me.id)
    status = str(getattr(member.status, "value", member.status))
    return status in ("administrator", "creator")


@router.message()
async def on_input(m: Message):
    uid = m.from_user.id
    st = state.get(uid)
    if not st:
        await m.answer("Menyu uchun /start ni bosing.")
        return

    # ---- narx / telefon / havola ----
    if st.startswith("p:"):
        key = st[2:]
        val = (m.text or "").strip()
        if not val:
            await m.answer("❌ Matn yuboring.")
            return
        if key == "markup":
            try:
                num = float(val.replace("$", "").replace(" ", "").replace(",", "."))
                if num < 0:
                    raise ValueError
            except ValueError:
                await m.answer("❌ Faqat musbat raqam yuboring, masalan: 50")
                return
            val = int(num) if num.is_integer() else num
        db.set_setting(key, val)
        state.pop(uid, None)
        text, markup = price_menu()
        await m.answer("✅ Saqlandi.\n\n" + text, reply_markup=markup)
        return

    # ---- guruh/kanal: havola, ID yoki forward ----
    fwd_chat_id = None
    fo = getattr(m, "forward_origin", None)
    if fo is not None:
        fchat = getattr(fo, "chat", None) or getattr(fo, "sender_chat", None)
        if fchat is not None:
            fwd_chat_id = fchat.id
    raw = (m.text or m.caption or "").strip()
    if not raw and not fwd_chat_id:
        await m.answer("❌ Havola, ID yoki forward qilingan xabar yuboring.")
        return

    try:
        if st == "src":
            ent = await resolve_chat(str(fwd_chat_id) if fwd_chat_id else raw, join=True)
            if isinstance(ent, User):
                await m.answer("❌ Bu foydalanuvchi, guruh yoki kanal yuboring.")
                return
            cid = utils.get_peer_id(ent)
            if cid in {i for k in ("dst", "log") for i, _ in db.list_chats(k)}:
                await m.answer("❌ Bu chat yuboruvchi/farq guruhi sifatida band, manba bo'la olmaydi.")
                return
            title = getattr(ent, "title", None) or str(cid)
            db.add_chat("src", cid, title)
            state.pop(uid, None)
            text, markup = src_menu()
            await m.answer(f"✅ Manba qo'shildi: {title}\n\n{text}", reply_markup=markup)
            return

        # dst / log
        chat = await bot_chat_from_input(raw, fwd_chat_id)
        if not await ensure_bot_admin(chat.id):
            await m.answer("❌ Bot u yerda admin emas. Botni ADMIN qiling va qayta yuboring.")
            return
        if chat.id in {i for i, _ in db.list_chats("src")}:
            await m.answer("❌ Bu chat manba sifatida qo'shilgan. Boshqasini yuboring.")
            return
        other = "log" if st == "dst" else "dst"
        if chat.id in {i for i, _ in db.list_chats(other)}:
            await m.answer(f"❌ Bu chat allaqachon \"{CHAT_NAMES[other]}\" sifatida belgilangan.")
            return
        title = chat.title or str(chat.id)
        db.add_chat(st, chat.id, title, single=True)
        state.pop(uid, None)
        text, markup = chat_menu(st)
        await m.answer(f"✅ Saqlandi.\n\n{text}", reply_markup=markup)

    except Exception as e:
        log.warning("kiritishda xato: %r", e)
        await m.answer(
            f"❌ Bajarib bo'lmadi: {type(e).__name__}\n"
            "Havola/ID to'g'riligini va userbot (yoki bot) u yerda a'zo/admin ekanini tekshiring."
        )
