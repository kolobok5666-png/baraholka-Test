"""Приватний чат: меню, майстер створення оголошення, публікація."""

import logging

from aiogram import Bot, F, Router
from aiogram.filters import Command, CommandStart, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, InputMediaPhoto, Message

import config
import db
import keyboards as kb
import runtime
import texts
from catalog import detect_category, subcategories
from states import STEP_STATE, AdForm

logger = logging.getLogger("v2.user")
router = Router()


# ---------------------------------------------------------------- helpers

async def _persist(state: FSMContext):
    uid = (await state.get_data()).get("user_id")
    if not uid:
        return
    step = ((await state.get_state()) or "").split(":")[-1]
    if step:
        await db.save_draft(uid, step, await state.get_data())


def _user_data(message: Message) -> dict:
    user = message.from_user
    return {
        "user_id": user.id,
        "username": user.username or "",
        "full_name": user.full_name,
        "photos": [],
        "delivery_keys": [],
        "delivery": [],
    }


async def _start_new(message: Message, state: FSMContext, category_key: str | None = None,
                     chat_id: int | None = None, thread_id: int | None = None):
    data = _user_data(message)
    if category_key:
        data["category_key"] = category_key
    if chat_id:
        data["chat_id"] = chat_id
    if thread_id:
        data["thread_id"] = thread_id
    await state.set_data(data)
    if category_key:
        await _ask_subcategory_or_photos(message, state)
    else:
        await state.set_state(AdForm.category)
        await message.answer(
            "➕ <b>Нове оголошення</b>\n\n"
            "Крок 1 із 9. Оберіть категорію товару:",
            reply_markup=kb.categories_kb(),
        )


async def _ask_subcategory_or_photos(message: Message, state: FSMContext):
    data = await state.get_data()
    cat = data.get("category_key")
    subs = subcategories(cat)
    if subs:
        await state.set_state(AdForm.subcategory)
        await message.answer(
            "Оберіть підкатегорію:", reply_markup=kb.subcategories_kb(cat)
        )
    else:
        await _ask_photos(message, state)


async def _ask_photos(message: Message, state: FSMContext):
    data = await state.get_data()
    count = len(data.get("photos") or [])
    await state.set_state(AdForm.photos)
    await _persist(state)
    await message.answer(
        f"📸 <b>Крок 2 із 9. Фотографії</b>\n\n"
        f"Надішліть до {config.MAX_PHOTOS} фото товару (можна альбомом).\n"
        f"Додано: {count}/{config.MAX_PHOTOS}.",
        reply_markup=kb.photos_kb(count),
    )


async def _ask_title(message: Message, state: FSMContext):
    await state.set_state(AdForm.title)
    await _persist(state)
    await message.answer("📦 <b>Крок 3 із 9. Назва товару</b>\n\nНапишіть коротку назву (3–120 символів).",
                         reply_markup=kb.cancel_kb())


async def _ask_description(message: Message, state: FSMContext):
    await state.set_state(AdForm.description)
    await _persist(state)
    await message.answer(
        "📝 <b>Крок 4 із 9. Опис</b>\n\n"
        "Опишіть стан, особливості, комплектацію (10–2000 символів).",
        reply_markup=kb.cancel_kb(),
    )


async def _ask_price(message: Message, state: FSMContext):
    await state.set_state(AdForm.price)
    await _persist(state)
    await message.answer("💰 <b>Крок 5 із 9. Ціна</b>\n\nОберіть варіант:",
                         reply_markup=kb.price_kb())


async def _ask_city(message: Message, state: FSMContext):
    await state.set_state(AdForm.city)
    await _persist(state)
    await message.answer("📍 <b>Крок 6 із 9. Місто</b>\n\nНапишіть назву міста.",
                         reply_markup=kb.cancel_kb())


async def _ask_delivery(message: Message, state: FSMContext):
    data = await state.get_data()
    await state.set_state(AdForm.delivery)
    await _persist(state)
    await message.answer(
        "🚚 <b>Крок 7 із 9. Доставка</b>\n\nОберіть один або кілька варіантів:",
        reply_markup=kb.delivery_kb(data.get("delivery_keys") or []),
    )


async def _ask_contact(message: Message, state: FSMContext):
    await state.set_state(AdForm.contact)
    await _persist(state)
    await message.answer(
        "👤 <b>Крок 8 із 9. Контакт продавця</b>\n\n"
        "Показати ваш Telegram-профіль чи приховати контакт і приймати "
        "повідомлення через бота?",
        reply_markup=kb.contact_kb(),
    )


async def _show_preview(message: Message, state: FSMContext):
    data = await state.get_data()
    await state.set_state(AdForm.preview)
    await _persist(state)
    await message.answer(texts.preview_text(data), reply_markup=kb.preview_kb())


async def _prompt_step(message: Message, state: FSMContext, step: str):
    if step == "category":
        await state.set_state(AdForm.category)
        await message.answer("Оберіть категорію:", reply_markup=kb.categories_kb())
    elif step == "subcategory":
        await _ask_subcategory_or_photos(message, state)
    elif step == "photos":
        await _ask_photos(message, state)
    elif step == "title":
        await _ask_title(message, state)
    elif step == "description":
        await _ask_description(message, state)
    elif step == "price":
        await _ask_price(message, state)
    elif step == "price_value":
        await state.set_state(AdForm.price_value)
        await message.answer("Введіть ціну числом у гривнях:", reply_markup=kb.cancel_kb())
    elif step == "city":
        await _ask_city(message, state)
    elif step == "delivery":
        await _ask_delivery(message, state)
    elif step == "contact":
        await _ask_contact(message, state)
    else:
        await _show_preview(message, state)


def _ad_link(chat, message_id: int) -> str:
    if getattr(chat, "username", None):
        return f"https://t.me/{chat.username}/{message_id}"
    internal = str(chat.id)
    if internal.startswith("-100"):
        internal = internal[4:]
    elif internal.startswith("-"):
        internal = internal[1:]
    return f"https://t.me/c/{internal}/{message_id}"


# ---------------------------------------------------------------- menu

@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    if message.chat.type != "private" or not message.from_user:
        return
    await db.upsert_user(message.from_user.id, message.from_user.username, message.from_user.full_name)

    parts = (message.text or "").split(maxsplit=1)
    payload = parts[1].strip() if len(parts) > 1 else ""

    if payload and "_" in payload:
        raw_chat, raw_thread = payload.split("_", 1)
        if raw_chat.lstrip("-").isdigit() and raw_thread.isdigit():
            chat_id, thread_id = int(raw_chat), int(raw_thread)
            topic = await db.get_topic(chat_id, thread_id)
            if not topic or not topic["category_key"]:
                await message.answer(
                    "❌ Не бачу цю гілку в базі.\n"
                    "Адміністратор має виконати /scan у боті."
                )
                return
            await _start_new(
                message, state,
                category_key=topic["category_key"],
                chat_id=chat_id,
                thread_id=thread_id,
            )
            return

    await message.answer(
        "👋 Вітаю в <b>Барахолка України</b>!\n\n"
        "Тут можна створити оголошення, і воно автоматично з'явиться "
        "в потрібній темі групи.\n\nОберіть дію:",
        reply_markup=kb.main_menu(),
    )


@router.callback_query(F.data == "menu:home")
async def menu_home(q: CallbackQuery, state: FSMContext):
    await q.answer()
    await state.clear()
    await q.message.answer("🏠 Головне меню. Оберіть дію:", reply_markup=kb.main_menu())


@router.callback_query(F.data == "menu:rules")
async def menu_rules(q: CallbackQuery):
    await q.answer()
    await q.message.answer(texts.RULES_TEXT)


@router.callback_query(F.data.in_({"menu:my", "menu:search", "menu:fav", "menu:notify"}))
async def menu_soon(q: CallbackQuery):
    await q.answer(texts.STAGE_SOON, show_alert=True)


@router.callback_query(F.data == "menu:new")
async def menu_new(q: CallbackQuery, state: FSMContext):
    await q.answer()
    uid = q.from_user.id
    draft = await db.get_draft(uid)
    if draft:
        await q.message.answer(
            "У вас є незавершена чернетка. Продовжити її чи почати нове оголошення?",
            reply_markup=kb.draft_kb(),
        )
        return
    await _start_new(q.message, state)


@router.callback_query(F.data == "draft:new")
async def draft_new(q: CallbackQuery, state: FSMContext):
    await q.answer()
    await db.delete_draft(q.from_user.id)
    await _start_new(q.message, state)


@router.callback_query(F.data == "draft:continue")
async def draft_continue(q: CallbackQuery, state: FSMContext):
    await q.answer()
    draft = await db.get_draft(q.from_user.id)
    if not draft:
        await q.message.answer("Чернетку не знайдено. Оберіть дію:", reply_markup=kb.main_menu())
        return
    await state.set_data(draft["data"])
    await _prompt_step(q.message, state, draft["step"])


# ---------------------------------------------------------------- wizard

@router.callback_query(F.data.startswith("cat:"))
async def choose_category(q: CallbackQuery, state: FSMContext):
    await q.answer()
    data = await state.get_data()
    if not data.get("user_id"):
        await q.message.answer("Спочатку натисніть /start")
        return
    cat = q.data.split(":", 1)[1]
    await state.update_data(category_key=cat)
    await _ask_subcategory_or_photos(q.message, state)


@router.callback_query(F.data.startswith("sub:"))
async def choose_subcategory(q: CallbackQuery, state: FSMContext):
    await q.answer()
    data = await state.get_data()
    cat = data.get("category_key")
    try:
        index = int(q.data.split(":", 1)[1])
        title = subcategories(cat)[index]
    except (ValueError, IndexError):
        await q.message.answer("Не вдалося обрати підкатегорію.")
        return
    await state.update_data(subcategory=title)
    await _ask_photos(q.message, state)


@router.callback_query(F.data == "photos:clear")
async def photos_clear(q: CallbackQuery, state: FSMContext):
    await q.answer("Очищено")
    await state.update_data(photos=[])
    await q.message.answer("Фото очищено. Надішліть нові.", reply_markup=kb.photos_kb(0))


@router.callback_query(F.data == "photos:done")
async def photos_done(q: CallbackQuery, state: FSMContext):
    await q.answer()
    data = await state.get_data()
    if not data.get("photos"):
        await q.message.answer(
            "Можна додати фото або продовжити без них.",
            reply_markup=kb.photos_kb(0),
        )
        return
    await _ask_title(q.message, state)


@router.callback_query(F.data.startswith("price:"))
async def choose_price(q: CallbackQuery, state: FSMContext):
    await q.answer()
    kind = q.data.split(":", 1)[1]
    if kind == "fixed":
        await state.set_state(AdForm.price_value)
        await state.update_data(price_kind="fixed")
        await _persist(state)
        await q.message.answer("Введіть ціну числом у гривнях (напр. 15000):",
                               reply_markup=kb.cancel_kb())
        return
    await state.update_data(price_kind=kind, price_value=None)
    data = await state.get_data()
    if data.get("_edit"):
        await state.update_data(_edit=False)
        await _show_preview(q.message, state)
    else:
        await _ask_city(q.message, state)


@router.callback_query(F.data.startswith("deliv:"))
async def choose_delivery(q: CallbackQuery, state: FSMContext):
    action = q.data.split(":", 1)[1]
    data = await state.get_data()
    keys = list(data.get("delivery_keys") or [])
    if action == "done":
        if not keys:
            await q.answer("Оберіть хоча б один варіант", show_alert=True)
            return
        await q.answer()
        await state.update_data(
            delivery=[kb.delivery_label(keys)], delivery_keys=keys
        )
        if data.get("_edit"):
            await state.update_data(_edit=False)
            await _show_preview(q.message, state)
        else:
            await _ask_contact(q.message, state)
        return

    if action in keys:
        keys.remove(action)
    else:
        keys.append(action)
    await state.update_data(delivery_keys=keys)
    await q.answer()
    await q.message.edit_reply_markup(reply_markup=kb.delivery_kb(keys))


@router.callback_query(F.data.startswith("contact:"))
async def choose_contact(q: CallbackQuery, state: FSMContext):
    await q.answer()
    mode = q.data.split(":", 1)[1]
    data = await state.get_data()
    username = data.get("username") or ""
    if mode == "username" and not username:
        await q.answer(
            "У вашому профілі немає @username. Оберіть «Через бота».",
            show_alert=True,
        )
        return
    await state.update_data(
        contact_mode=mode,
        contact_username=username if mode == "username" else "",
        _edit=False,
    )
    await _show_preview(q.message, state)


@router.callback_query(F.data == "preview:show")
async def preview_show(q: CallbackQuery, state: FSMContext):
    await q.answer()
    await _show_preview(q.message, state)


@router.callback_query(F.data == "preview:edit")
async def preview_edit(q: CallbackQuery):
    await q.answer()
    await q.message.answer("Що змінити?", reply_markup=kb.edit_fields_kb())


@router.callback_query(F.data.startswith("edit:"))
async def edit_field(q: CallbackQuery, state: FSMContext):
    await q.answer()
    field = q.data.split(":", 1)[1]
    await state.update_data(_edit=True)
    if field == "title":
        await _ask_title(q.message, state)
    elif field == "description":
        await _ask_description(q.message, state)
    elif field == "price":
        await _ask_price(q.message, state)
    elif field == "city":
        await _ask_city(q.message, state)
    elif field == "delivery":
        await _ask_delivery(q.message, state)
    elif field == "contact":
        await _ask_contact(q.message, state)
    elif field == "photos":
        await _ask_photos(q.message, state)


@router.callback_query(F.data == "wizard:back")
async def wizard_back(q: CallbackQuery, state: FSMContext):
    await q.answer()
    data = await state.get_data()
    step = ((await state.get_state()) or "").split(":")[-1]
    prev = {
        "subcategory": "category",
        "photos": "subcategory" if subcategories(data.get("category_key")) else "category",
        "title": "photos",
        "description": "title",
        "price": "description",
        "price_value": "price",
        "city": "price",
        "delivery": "city",
        "contact": "delivery",
        "preview": "contact",
    }.get(step, "category")
    await _prompt_step(q.message, state, prev)


@router.callback_query(F.data == "wizard:cancel")
async def wizard_cancel(q: CallbackQuery, state: FSMContext):
    await q.answer("Скасовано")
    await state.clear()
    await db.delete_draft(q.from_user.id)
    await q.message.answer("❌ Створення скасовано.", reply_markup=kb.main_menu())


@router.callback_query(F.data.startswith("ad:contact:"))
async def ad_contact(q: CallbackQuery):
    await q.answer(
        "🔒 Продавець обрав зв'язок через бота. Ця функція з'явиться на етапі 3.",
        show_alert=True,
    )


# ---------------------------------------------------------------- cancel

@router.message(StateFilter(AdForm), Command("cancel"))
async def cancel_command(message: Message, state: FSMContext):
    await state.clear()
    await db.delete_draft(message.from_user.id)
    await message.answer("❌ Скасовано.", reply_markup=kb.main_menu())


@router.message(StateFilter(AdForm), F.text.lower().in_({"скасувати", "стоп", "відміна"}))
async def cancel_word(message: Message, state: FSMContext):
    await state.clear()
    await db.delete_draft(message.from_user.id)
    await message.answer("❌ Скасовано.", reply_markup=kb.main_menu())


# ---------------------------------------------------------------- inputs

async def _after_field(message: Message, state: FSMContext, next_step: str):
    data = await state.get_data()
    if data.get("_edit"):
        await state.update_data(_edit=False)
        await _show_preview(message, state)
    else:
        await _prompt_step(message, state, next_step)


@router.message(StateFilter(AdForm.photos), F.photo)
async def photo_input(message: Message, state: FSMContext):
    data = await state.get_data()
    photos = list(data.get("photos") or [])
    if len(photos) >= config.MAX_PHOTOS:
        await message.answer(
            f"Максимум {config.MAX_PHOTOS} фото. Натисніть ✅ Далі.",
            reply_markup=kb.photos_kb(len(photos)),
        )
        return
    photos.append(message.photo[-1].file_id)
    await state.update_data(photos=photos)
    await _persist(state)
    if len(photos) == 1:
        await message.answer(
            f"📸 Додано 1/{config.MAX_PHOTOS}. Надішліть ще або натисніть ✅ Далі.",
            reply_markup=kb.photos_kb(len(photos)),
        )


@router.message(StateFilter(AdForm.photos))
async def photo_not_photo(message: Message, state: FSMContext):
    data = await state.get_data()
    await message.answer(
        "📸 На цьому кроці надішліть фото (або натисніть ✅ Далі / ❌ Скасувати).",
        reply_markup=kb.photos_kb(len(data.get("photos") or [])),
    )


@router.message(StateFilter(AdForm.title), F.text)
async def title_input(message: Message, state: FSMContext):
    title = " ".join(message.text.split())
    if not (3 <= len(title) <= 120):
        await message.answer("Назва має бути від 3 до 120 символів. Спробуйте ще раз.")
        return
    await state.update_data(title=title)
    await _after_field(message, state, "description")


@router.message(StateFilter(AdForm.description), F.text)
async def description_input(message: Message, state: FSMContext):
    description = message.text.strip()
    if not (10 <= len(description) <= 2000):
        await message.answer("Опис має бути від 10 до 2000 символів. Спробуйте ще раз.")
        return
    await state.update_data(description=description)
    await _after_field(message, state, "price")


@router.message(StateFilter(AdForm.price_value), F.text)
async def price_value_input(message: Message, state: FSMContext):
    raw = message.text.replace(" ", "").replace("грн", "").replace("₴", "").strip()
    if not raw.isdigit() or not (1 <= int(raw) <= 10 ** 9):
        await message.answer("Введіть ціну числом, напр. 15000.")
        return
    await state.update_data(price_kind="fixed", price_value=int(raw))
    await _after_field(message, state, "city")


@router.message(StateFilter(AdForm.city), F.text)
async def city_input(message: Message, state: FSMContext):
    city = " ".join(message.text.split())
    if not (2 <= len(city) <= 40):
        await message.answer("Назва міста має бути від 2 до 40 символів.")
        return
    await state.update_data(city=city)
    await _after_field(message, state, "delivery")


# ---------------------------------------------------------------- publish

@router.callback_query(F.data == "preview:publish")
async def publish_ad(q: CallbackQuery, state: FSMContext, bot: Bot):
    await q.answer()
    data = await state.get_data()
    if not data.get("title") or not data.get("city"):
        await q.message.answer("Не вистачає даних. Заповніть оголошення ще раз.")
        return

    cat = data.get("category_key")
    chat_ref = data.get("chat_id") or config.GROUP_CHAT_ID
    if not chat_ref:
        await q.message.answer(
            "❌ Не налаштована група для публікації (GROUP_CHAT_ID)."
        )
        return

    try:
        chat = await bot.get_chat(chat_ref)
    except Exception as e:
        logger.warning("get_chat failed: %s", e)
        await q.message.answer("❌ Не можу знайти групу для публікації.")
        return

    thread_id = data.get("thread_id")
    if not thread_id:
        topic = await db.find_topic_for_category(chat.id, cat)
        if not topic:
            await q.message.answer(
                "❌ Для цієї категорії не знайдено тему в групі.\n"
                "Адміністратор має виконати /scan."
            )
            return
        thread_id = topic["thread_id"]

    ad_id = await db.create_ad(data)

    username = data.get("username") or ""
    contact_url = (
        f"https://t.me/{username}"
        if data.get("contact_mode") == "username" and username
        else None
    )
    markup = kb.ad_contact_kb(ad_id, contact_url)

    full_text = texts.build_ad_text(data)
    photos = data.get("photos") or []
    message_ids: list[int] = []

    try:
        if not photos:
            msg = await bot.send_message(
                chat.id, full_text, reply_markup=markup, message_thread_id=thread_id
            )
            message_ids.append(msg.message_id)
        elif len(photos) == 1:
            caption = full_text if len(full_text) <= 1024 else texts.build_short_caption(data)
            msg = await bot.send_photo(
                chat.id,
                photo=photos[0],
                caption=caption,
                reply_markup=markup,
                message_thread_id=thread_id,
            )
            message_ids.append(msg.message_id)
            if len(full_text) > 1024:
                extra = await bot.send_message(
                    chat.id, full_text, message_thread_id=thread_id
                )
                message_ids.append(extra.message_id)
        else:
            caption = full_text if len(full_text) <= 1024 else texts.build_short_caption(data)
            media = [
                InputMediaPhoto(media=file_id, parse_mode="HTML") for file_id in photos
            ]
            media[0] = InputMediaPhoto(
                media=photos[0], caption=caption, parse_mode="HTML"
            )
            sent = await bot.send_media_group(
                chat.id, media=media, message_thread_id=thread_id
            )
            message_ids.extend(m.message_id for m in sent)
            if len(full_text) > 1024:
                extra = await bot.send_message(
                    chat.id, full_text, message_thread_id=thread_id
                )
                message_ids.append(extra.message_id)
            btn = await bot.send_message(
                chat.id,
                "💬 Зв'язатися з продавцем:",
                reply_markup=markup,
                message_thread_id=thread_id,
            )
            message_ids.append(btn.message_id)
    except Exception as e:
        logger.exception("publish failed: %s", e)
        await db.delete_ad(ad_id)
        await q.message.answer(
            "❌ Не вдалося опублікувати. Перевірте, що бот адмін групи "
            "і має право писати в цю тему."
        )
        return

    await db.mark_ad_published(ad_id, chat.id, thread_id, message_ids)

    # Прибираємо кнопку-підказку з гілки, якщо вона там була.
    prompt = runtime.prompts.pop((chat.id, thread_id), None)
    if prompt:
        try:
            await bot.delete_message(chat.id, prompt["message_id"])
        except Exception:
            pass

    link = _ad_link(chat, message_ids[0])
    await state.clear()
    await db.delete_draft(q.from_user.id)
    await q.message.answer(
        f"✅ <b>Оголошення опубліковано!</b>\n\n"
        f"Категорія: {texts.CATEGORY_TITLE.get(cat, cat)}\n"
        f"<a href=\"{link}\">Відкрити в групі</a>",
        reply_markup=kb.main_menu(),
        disable_web_page_preview=True,
    )
