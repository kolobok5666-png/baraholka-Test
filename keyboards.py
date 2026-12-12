"""Inline-клавіатури."""

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from catalog import CATEGORIES, CATEGORY_TITLE, subcategories


def main_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="➕ Подати оголошення", callback_data="menu:new")],
            [
                InlineKeyboardButton(text="📦 Мої оголошення", callback_data="menu:my"),
                InlineKeyboardButton(text="🔎 Пошук товарів", callback_data="menu:search"),
            ],
            [
                InlineKeyboardButton(text="❤️ Обране", callback_data="menu:fav"),
                InlineKeyboardButton(text="🔔 Мої сповіщення", callback_data="menu:notify"),
            ],
            [InlineKeyboardButton(text="ℹ️ Правила та допомога", callback_data="menu:rules")],
        ]
    )


def categories_kb() -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton(text=cat["title"], callback_data=f"cat:{cat['key']}")]
        for cat in CATEGORIES
    ]
    rows.append([InlineKeyboardButton(text="🏠 Головне меню", callback_data="menu:home")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def subcategories_kb(category_key: str) -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton(text=title, callback_data=f"sub:{index}")]
        for index, title in enumerate(subcategories(category_key))
    ]
    rows.append(
        [
            InlineKeyboardButton(text="⬅️ Назад", callback_data="wizard:back"),
            InlineKeyboardButton(text="❌ Скасувати", callback_data="wizard:cancel"),
        ]
    )
    return InlineKeyboardMarkup(inline_keyboard=rows)


def photos_kb(count: int) -> InlineKeyboardMarkup:
    rows = [
        [
            InlineKeyboardButton(text="✅ Далі", callback_data="photos:done"),
            InlineKeyboardButton(text=f"🗑 Очистити ({count})", callback_data="photos:clear"),
        ],
        [
            InlineKeyboardButton(text="⬅️ Назад", callback_data="wizard:back"),
            InlineKeyboardButton(text="❌ Скасувати", callback_data="wizard:cancel"),
        ],
    ]
    return InlineKeyboardMarkup(inline_keyboard=rows)


def price_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="💰 Вказати ціну", callback_data="price:fixed")],
            [
                InlineKeyboardButton(text="🤝 Договірна", callback_data="price:deal"),
                InlineKeyboardButton(text="🎁 Безкоштовно", callback_data="price:free"),
            ],
            [
                InlineKeyboardButton(text="⬅️ Назад", callback_data="wizard:back"),
                InlineKeyboardButton(text="❌ Скасувати", callback_data="wizard:cancel"),
            ],
        ]
    )


DELIVERY_OPTIONS = [
    ("nova", "📦 Нова пошта"),
    ("ukr", "📮 Укрпошта"),
    ("pickup", "🏬 Самовивіз"),
    ("meet", "🤝 Особиста зустріч"),
    ("other", "🚚 Інше"),
]


def delivery_kb(selected) -> InlineKeyboardMarkup:
    selected = set(selected or [])
    rows = []
    for key, label in DELIVERY_OPTIONS:
        mark = "✅ " if key in selected else ""
        rows.append(
            [InlineKeyboardButton(text=mark + label, callback_data=f"deliv:{key}")]
        )
    rows.append([InlineKeyboardButton(text="➡️ Далі", callback_data="deliv:done")])
    rows.append(
        [
            InlineKeyboardButton(text="⬅️ Назад", callback_data="wizard:back"),
            InlineKeyboardButton(text="❌ Скасувати", callback_data="wizard:cancel"),
        ]
    )
    return InlineKeyboardMarkup(inline_keyboard=rows)


def delivery_label(keys) -> str:
    mapping = dict(DELIVERY_OPTIONS)
    return ", ".join(mapping[key].split(" ", 1)[1] for key in keys if key in mapping)


def contact_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="👤 Мій Telegram-профіль", callback_data="contact:username"
                )
            ],
            [
                InlineKeyboardButton(
                    text="🔒 Через бота (приховати)", callback_data="contact:bot"
                )
            ],
            [
                InlineKeyboardButton(text="⬅️ Назад", callback_data="wizard:back"),
                InlineKeyboardButton(text="❌ Скасувати", callback_data="wizard:cancel"),
            ],
        ]
    )


def preview_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="✅ Опублікувати", callback_data="preview:publish")],
            [InlineKeyboardButton(text="✏️ Редагувати", callback_data="preview:edit")],
            [InlineKeyboardButton(text="❌ Скасувати", callback_data="wizard:cancel")],
        ]
    )


def edit_fields_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="📦 Назва", callback_data="edit:title"),
                InlineKeyboardButton(text="📝 Опис", callback_data="edit:description"),
            ],
            [
                InlineKeyboardButton(text="💰 Ціна", callback_data="edit:price"),
                InlineKeyboardButton(text="📍 Місто", callback_data="edit:city"),
            ],
            [
                InlineKeyboardButton(text="🚚 Доставка", callback_data="edit:delivery"),
                InlineKeyboardButton(text="👤 Контакт", callback_data="edit:contact"),
            ],
            [InlineKeyboardButton(text="🖼 Фото", callback_data="edit:photos")],
            [InlineKeyboardButton(text="⬅️ До перегляду", callback_data="preview:show")],
        ]
    )


def draft_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="▶️ Продовжити чернетку", callback_data="draft:continue")],
            [InlineKeyboardButton(text="🆕 Почати нове", callback_data="draft:new")],
        ]
    )


def cancel_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="❌ Скасувати", callback_data="wizard:cancel")]
        ]
    )


def ad_contact_kb(ad_id: int, url: str | None) -> InlineKeyboardMarkup:
    if url:
        button = InlineKeyboardButton(text="💬 Написати продавцю", url=url)
    else:
        button = InlineKeyboardButton(
            text="💬 Написати через бота", callback_data=f"ad:contact:{ad_id}"
        )
    return InlineKeyboardMarkup(inline_keyboard=[[button]])


def prompt_kb(bot_username: str, chat_id: int, thread_id: int) -> InlineKeyboardMarkup:
    url = f"https://t.me/{bot_username}?start={chat_id}_{thread_id}"
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="➕ Створити оголошення", url=url)]
        ]
    )
