"""Тексти, ціни та єдиний шаблон оголошення."""

from html import escape

from catalog import CATEGORY_TITLE


def money(value: int) -> str:
    return f"{int(value):,}".replace(",", " ")


def price_text(kind: str | None, value: int | None) -> str:
    if kind == "free":
        return "Безкоштовно"
    if kind == "deal":
        return "Договірна"
    if kind == "fixed" and value:
        return f"{money(value)} грн"
    return "Договірна"


def seller_text(contact_mode: str | None, username: str | None, full_name: str | None) -> str:
    if contact_mode == "username" and username:
        return f"@{username}"
    if contact_mode == "username" and full_name:
        return escape(full_name)
    return "через бота (контакт приховано)"


def build_ad_text(data: dict) -> str:
    """Повний текст оголошення у єдиному шаблоні."""
    title = escape(data.get("title") or "")
    description = escape(data.get("description") or "")
    city = escape(data.get("city") or "")
    delivery = escape(", ".join(data.get("delivery") or []) or "За домовленістю")
    price = price_text(data.get("price_kind"), data.get("price_value"))
    seller = seller_text(
        data.get("contact_mode"), data.get("contact_username"), data.get("full_name")
    )

    lines = ["🟢 <b>ПРОДАЖ</b>", "", f"<b>{title}</b>"]
    if description:
        lines += ["", "📝 <b>Опис:</b>", description]
    lines += [
        "",
        f"💰 <b>Ціна:</b> {price}",
        f"📍 <b>Місто:</b> {city}",
        f"🚚 <b>Доставка:</b> {delivery}",
        "",
        f"👤 <b>Продавець:</b> {seller}",
    ]
    return "\n".join(lines)


def build_short_caption(data: dict) -> str:
    """Короткий підпис до альбому, якщо повний текст > 1024 символів."""
    title = escape(data.get("title") or "")
    price = price_text(data.get("price_kind"), data.get("price_value"))
    city = escape(data.get("city") or "")
    return f"🟢 <b>ПРОДАЖ</b>\n\n<b>{title}</b>\n💰 {price}\n📍 {city}"


def preview_text(data: dict) -> str:
    cat = CATEGORY_TITLE.get(data.get("category_key"), data.get("category_key") or "")
    sub = data.get("subcategory") or "—"
    photos = len(data.get("photos") or [])
    return (
        "👀 <b>Попередній перегляд</b>\n\n"
        f"Категорія: {cat}\n"
        f"Підкатегорія: {escape(sub)}\n"
        f"Фото: {photos}\n\n"
        "──────────────\n\n" + build_ad_text(data)
    )


RULES_TEXT = (
    "ℹ️ <b>Правила та допомога</b>\n\n"
    "1. Оголошення публікуються тільки через бота.\n"
    "2. Прямі повідомлення в тематичних гілках видаляються.\n"
    "3. Заборонені шахрайство, зброя, наркотики та інші незаконні товари.\n"
    "4. До 10 фото на оголошення.\n"
    "5. Оголошення активне 30 днів.\n\n"
    "Якщо щось не працює — напишіть адміністратору групи."
)

STAGE_SOON = "🚧 Цей розділ з'явиться на наступному етапі розробки."
