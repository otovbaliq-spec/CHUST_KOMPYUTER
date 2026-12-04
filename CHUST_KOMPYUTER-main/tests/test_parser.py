from app.parser import build_post, parse

AD = """💻 Lenovo ThinkPad T14
Intel Core i5-1135G7
RAM 16GB DDR4
SSD 512GB NVMe
Ekran 14" FHD
Narxi: 300$
Aloqa: +998 90 123 45 67
@seller_uz
Manzil: Toshkent
"""


def test_basic_ad_with_markup():
    p = parse(AD, 50)
    assert p.old_price == 300 and p.new_price == 350
    assert p.specs == [
        "💻 Lenovo ThinkPad T14",
        "Intel Core i5-1135G7",
        "RAM 16GB DDR4",
        "SSD 512GB NVMe",
        'Ekran 14" FHD',
    ]
    assert any("998" in r for r in p.removed)
    assert any("Toshkent" in r for r in p.removed)


def test_single_line_with_thousand_space():
    p = parse("Asus ROG 16GB 512GB $1 200", 50)
    assert p.old_price == 1200 and p.new_price == 1250
    assert p.specs == ["Asus ROG 16GB 512GB"]


def test_price_not_swallowing_specs():
    p = parse("HP Pavilion\n$300 512GB SSD", 0)
    assert p.old_price == 300


def test_dollar_after_number_and_usd():
    assert parse("Dell Latitude i5\n450$", 0).old_price == 450
    assert parse("Dell Latitude i5\n450 usd", 0).old_price == 450
    assert parse("Dell Latitude i5\nNarx: 450", 0).old_price == 450


def test_som_price_ignored():
    assert parse("Dell Latitude i5\nNarxi: 4 500 000 so'm", 50) is None


def test_no_price():
    assert parse("Lenovo i5 16/512", 50) is None


def test_contact_stripped_from_spec_line():
    p = parse("Lenovo ThinkPad @seller\n300$", 0)
    assert p.specs == ["Lenovo ThinkPad"]


def test_second_price_line_removed():
    p = parse("Lenovo i5\n300$\nKelishilgan narx 280$", 10)
    assert p.new_price == 310
    assert any("280" in r for r in p.removed)


def test_build_post():
    t = build_post(7, ["Lenovo i5"], 350, "+998 90 000 00 00", "https://t.me/shop")
    assert t.startswith("#7")
    assert "💰 Narxi: $350" in t
    assert t.endswith("🔗 https://t.me/shop")
