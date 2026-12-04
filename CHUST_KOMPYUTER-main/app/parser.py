"""E'lon matnini tahlil qilish: xarakteristika + narx qoladi, qolgani o'chadi.
Telegramga bog'liq emas, shuning uchun alohida test qilish mumkin."""
import re
from dataclasses import dataclass

MIN_PRICE, MAX_PRICE = 20, 100_000

# 1 200 | 1.200 | 1,200 | 300 | 300.50  (probel ming ajratgich bo'lsa, undan keyin harf kelmasligi kerak:
# "$300 512GB" dagi 512 narxga qo'shilib ketmasligi uchun)
NUM = r"(\d{1,3}(?:[ .,]\d{3}(?!\d|\s?[A-Za-zА-Яа-яЁё]))+|\d+(?:[.,]\d+)?)"
CUR = r"(?:\$|usd|dollar|доллар|у\.?\s?е|y\.?\s?e)(?![A-Za-zА-Яа-яЁё])"
PRICE_RE = re.compile(
    rf"\$\s*{NUM}|{NUM}\s*{CUR}|(?:narx\w*|цена|price|cost)\W{{0,4}}{NUM}", re.I
)
SOM_RE = re.compile(r"\bso['’ʻ`‘]?m\b|\bсум\b|\bсўм\b|\buzs\b", re.I)
USD_HINT = re.compile(r"\$|usd|dollar|доллар|у\.?\s?е|y\.?\s?e", re.I)

URL_RE = re.compile(r"(?:https?://|www\.)\S+|(?:t|telegram)\.me/\S+|@\w{3,}", re.I)
PHONE_RE = re.compile(
    r"(?<![\w.])(?:\+?\d{1,3}[\s\-]?)?\(?\d{2}\)?[\s\-]?\d{3}[\s\-]?\d{2}[\s\-]?\d{2}(?!\d)"
)
CONTACT_LABEL_RE = re.compile(
    r"\b(?:tel|telefon|aloqa(?:\s+uchun)?|bog['ʻ’]lanish|manzil|admin|контакты?|тел)\b\.?:?",
    re.I,
)
TRIM_RE = re.compile(r"^[\s\-–—:|,.•*]+|[\s\-–—:|,.•*]+$")

SPEC_RE = re.compile(
    r"""
    \b(?:cpu|gpu|ram|ddr\d?|ssd|hdd|nvme|m\.2|ips|oled|fhd|qhd|wi-?fi|bluetooth|usb|hdmi|type-?c|
        rtx|gtx|radeon|nvidia|geforce|intel|core|celeron|pentium|ryzen|athlon|xeon|apple|macbook|
        windows|win\d+|lenovo|thinkpad|ideapad|legion|asus|vivobook|zenbook|rog|tuf|acer|aspire|
        nitro|predator|hp|dell|latitude|inspiron|xps|msi|huawei|samsung|surface|razer|gigabyte|
        toshiba|fujitsu)\b
    |\bi[3579]\b | \bi[3579][-\ ]?\d{3,5}\w* | \bm[123]\b
    |\d\s?(?:gb|tb|mb|гб|тб|hz|гц|inch|дюйм|wh|mah)\b
    |\d\s?(?:"|”|″)
    |\d+\s*/\s*\d+
    |protsessor|prosessor|xotira|operativ|videokarta|ekran|monitor|klaviatura|keyboard|batareya|
     batar|akkumulyator|kamera|noutbuk|laptop|kompyuter|display|touch|fingerprint|backlit|
     процессор|память|диск|экран|видеокарт|ноутбук|клавиатур|батаре|камера
    """,
    re.I | re.X,
)


@dataclass
class Parsed:
    specs: list[str]
    removed: list[str]
    old_price: float
    new_price: float


def to_num(s: str) -> float | None:
    s = re.sub(r"\s", "", s).strip(".,")
    if re.fullmatch(r"\d{1,3}([.,]\d{3})+", s):
        s = re.sub(r"[.,]", "", s)
    else:
        s = s.replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return None


def fmt_money(v: float) -> str:
    s = f"{v:,.0f}" if float(v).is_integer() else f"{v:,.2f}"
    return s.replace(",", " ")


def _clean(line: str) -> tuple[str, bool]:
    """Aloqa ma'lumotlarini olib tashlaydi. -> (tozalangan qator, aloqa topildimi)"""
    cleaned = URL_RE.sub("", line)
    cleaned = PHONE_RE.sub("", cleaned)
    had_contact = cleaned != line or bool(CONTACT_LABEL_RE.search(cleaned))
    cleaned = CONTACT_LABEL_RE.sub("", cleaned)
    cleaned = TRIM_RE.sub("", cleaned).strip()
    return cleaned, had_contact


def parse(text: str, markup: float = 0.0) -> Parsed | None:
    price: float | None = None
    specs: list[str] = []
    removed: list[str] = []

    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue

        # --- narx qatori ---
        val = None
        m = PRICE_RE.search(line)
        if m and not (SOM_RE.search(line) and not USD_HINT.search(line)):
            v = to_num(next(g for g in m.groups() if g))
            if v is not None and MIN_PRICE <= v <= MAX_PRICE:
                val = v
        if val is not None:
            if price is None:
                price = val
                rest, _ = _clean(PRICE_RE.sub(" ", line))
                if rest and SPEC_RE.search(rest):  # "i5 16/512 - 300$" kabi bitta qator
                    specs.append(rest)
            else:
                removed.append(line)
            continue

        # --- oddiy qator ---
        cleaned, _ = _clean(line)
        if cleaned and SPEC_RE.search(cleaned):
            specs.append(cleaned)
        else:
            removed.append(line)

    if price is None:
        return None

    if not specs:  # kalit so'z topilmasa: aloqasiz qatorlarni qoldiramiz
        keep, rest_removed = [], []
        for l in removed:
            cleaned, had = _clean(l)
            if not had and cleaned and not PRICE_RE.search(l):
                keep.append(l)
            else:
                rest_removed.append(l)
        specs, removed = keep, rest_removed

    return Parsed(specs, removed, price, price + markup)


def build_post(num: int, specs: list[str], new_price: float, phone: str = "", link: str = "") -> str:
    parts = [f"#{num}", "\n".join(specs), f"💰 Narxi: ${fmt_money(new_price)}"]
    footer = "\n".join(x for x in (f"📞 {phone}" if phone else "", f"🔗 {link}" if link else "") if x)
    if footer:
        parts.append(footer)
    return "\n\n".join(p for p in parts if p)


def build_diff(num: int, src_link: str, original: str, new_text: str, p: Parsed) -> str:
    diff = (
        f"#{num}  📎 {src_link}\n\n"
        f"━━ 📥 OLDINGI HOLAT ━━\n{original}\n\n"
        f"━━ 📤 KEYINGI HOLAT ━━\n{new_text}\n\n"
        f"━━ 🔄 FARQI ━━\n"
        f"💰 ${fmt_money(p.old_price)} → ${fmt_money(p.new_price)} "
        f"(+${fmt_money(p.new_price - p.old_price)})"
    )
    if p.removed:
        diff += "\n❌ O'chirilgan qatorlar:\n" + "\n".join(f"  • {r}" for r in p.removed)
    return diff[:4000]
