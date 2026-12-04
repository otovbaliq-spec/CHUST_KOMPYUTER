# PC Userbot + Admin Bot

Manba guruh/kanallardagi kompyuter e'lonlarini oladi → faqat **rasm + xarakteristika + narx** qoldiradi →
narxga admin belgilagan summani qo'shadi → shaxsiy kanalga `#1, #2, #3...` raqami bilan yuboradi →
yashirin guruhga **oldingi va keyingi holat farqini** yuboradi.

- **Userbot** (Telethon) — manbalarni o'qiydi, kerak bo'lsa guruh/kanalga o'zi qo'shiladi.
- **Admin bot** (aiogram 3) — barcha sozlamalar menyu orqali.

## Admin menyusi (/start)
1. Baza guruh/kanallar (manba) — havola, `@username`, ID yoki forward orqali qo'shish/o'chirish
2. Yuboruvchi kanal — shaxsiy kanal (bot **admin** bo'lishi shart)
3. Farq guruhi — oldin/keyin ko'rsatiladigan yashirin guruh (bot **admin** bo'lishi shart)
4. Narx — qo'shiladigan summa (masalan `50`), telefon raqam, Telegram havola

Misol: manbada `$300`, admin summasi `50` → kanalga `$350` chiqadi.

## 1. Tayyorgarlik
1. https://my.telegram.org → **API development tools** → `API_ID`, `API_HASH`
2. @BotFather → yangi bot → `BOT_TOKEN`
3. O'z Telegram ID ingiz (@userinfobot) → `ADMIN_IDS`
4. Botni shaxsiy kanal va farq guruhiga **admin** qiling
5. Qiymatlar `app/config.py` dagi `_DEFAULTS` ichida kod bilan birga turadi. `.env` yoki Railway Variables berilsa, ular ustun bo'ladi

## 2. Userbot sessiyasini olish (bir marta, kompyuteringizda)
```bash
pip install -r requirements.txt
python login.py
```
Telefon raqam, kod (va 2FA parol) so'raydi. Chiqqan uzun satrni `.env` dagi `SESSION_STRING=` ga qo'ying.
⚠️ Bu satr akkauntingizga to'liq kirish beradi — hech kimga bermang, GitHub ga yuklamang (`.env` `.gitignore` da).
Imkon bo'lsa, asosiy raqam o'rniga alohida raqam ishlating.

## 3-0. Railway
1. Repozitoriyni **Private** qiling, Railway → New → Deploy from GitHub repo (Dockerfile avtomatik topiladi).
2. Alohida sozlash shart emas — qiymatlar kod ichida. (Xohlasangiz Variables bo'limida `API_ID`, `API_HASH`, `BOT_TOKEN`, `ADMIN_IDS`, `SESSION_STRING` ni berib, kodagisini bekor qilishingiz mumkin.)
3. Admin menyudagi sozlamalar (`data/bot.db`) redeploy da o'chib ketmasligi uchun: Service → **Volumes** → mount path `/srv/data` (yoki istalgan; `RAILWAY_VOLUME_MOUNT_PATH` avtomatik olinadi).
4. Bir vaqtda faqat **1 ta** nusxa ishlasin (replicas = 1), aks holda bot `Conflict` xatosini beradi.

## 3a. Serverda ishga tushirish — Docker (tavsiya)
```bash
git clone <repo-url> pc-userbot && cd pc-userbot
cp .env.example .env && nano .env
docker compose up -d --build
docker compose logs -f
```

## 3b. Serverda ishga tushirish — systemd
```bash
git clone <repo-url> /opt/pc-userbot && cd /opt/pc-userbot
python3 -m venv venv && ./venv/bin/pip install -r requirements.txt
cp .env.example .env && nano .env
cp pc-userbot.service /etc/systemd/system/
systemctl daemon-reload && systemctl enable --now pc-userbot
journalctl -u pc-userbot -f
```

## GitHub ga yuklash
```bash
git init && git add . && git commit -m "PC userbot"
git branch -M main
git remote add origin https://github.com/<user>/<repo>.git
git push -u origin main
```

## Testlar
```bash
pip install pytest && pytest -q
```

## Muhim eslatmalar
- Narx `$300`, `300$`, `300 usd`, `300 у.е`, `Narx: 300` ko'rinishlarida taniladi. So'mdagi narxlar o'tkazib yuboriladi
  (farq guruhiga "Narx topilmadi" xabari boradi).
- Xarakteristika qatorlari kalit so'zlar bo'yicha topiladi (`SPEC_RE`, `app/parser.py`). Kerak bo'lsa so'z qo'shing.
- Bir xil e'lon ikki marta yuborilmaydi. Raqamlash (`#N`) bazada saqlanadi, qayta ishga tushganda davom etadi.
- Ma'lumotlar `data/bot.db` da saqlanadi (Docker da `./data` papkasi).
