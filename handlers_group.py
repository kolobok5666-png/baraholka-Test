"""Група: сканування тем, видалення прямих постів, підказка; адмін-команди."""

import logging
import time

from aiogram import Bot, F, Router
from aiogram.filters import Command
from aiogram.types import Message

import config
import db
import keyboards as kb
import runtime
from catalog import CATEGORY_TITLE, detect_category

logger = logging.getLogger("v2.group")
router = Router()


async def scan_topics(bot: Bot, chat_ref):
    """Сканує гілки групи і зберігає їх у базу. Повертає (chat, rows)."""
    chat = await bot.get_chat(chat_ref)
    topics = await bot.get_forum_topics(chat_id=chat.id)
    rows = []
    for topic in topics:
        rows.append(
            {
                "thread_id": topic.message_thread_id,
                "name": topic.name or "",
                "category_key": detect_category(topic.name or ""),
            }
        )
    await db.replace_topics(chat.id, rows)
    for row in rows:
        logger.info(
            "TOPIC chat=%s thread=%s name=%r cat=%s",
            chat.id, row["thread_id"], row["name"], row["category_key"],
        )
    logger.info("TOPIC SCAN chat=%s topics=%s", chat.id, len(rows))
    return chat, rows


def _is_target_chat(chat) -> bool:
    if not config.GROUP_CHAT_ID:
        return False
    if isinstance(config.GROUP_CHAT_ID, int):
        return chat.id == config.GROUP_CHAT_ID
    return (chat.username or "").lower() == str(config.GROUP_CHAT_ID).lstrip("@").lower()


@router.message(
    F.chat.type.in_({"group", "supergroup"}),
    ~F.text.startswith("/"),
)
async def moderate_group(message: Message, bot: Bot):
    chat = message.chat
    if not _is_target_chat(chat):
        return

    thread_id = message.message_thread_id
    if not thread_id:
        return

    topic = await db.get_topic(chat.id, thread_id)
    if not topic or not topic["category_key"]:
        return

    user = message.from_user
    if not user or user.is_bot:
        return
    if config.ADMIN_ID and user.id == config.ADMIN_ID:
        return

    try:
        member = await bot.get_chat_member(chat.id, user.id)
        if member.status in ("administrator", "creator"):
            return
    except Exception:
        pass

    try:
        await bot.delete_message(chat.id, message.message_id)
    except Exception as e:
        logger.warning("delete failed chat=%s msg=%s: %s", chat.id, message.message_id, e)
        return

    now_ts = time.monotonic()
    key = (chat.id, thread_id)
    last = runtime.prompts.get(key)
    if last and now_ts - last["ts"] < config.PROMPT_COOLDOWN:
        return

    if last:
        try:
            await bot.delete_message(chat.id, last["message_id"])
        except Exception:
            pass

    try:
        prompt = await bot.send_message(
            chat.id,
            "🤖 <b>Хочете продати товар?</b>\n"
            "Натисніть кнопку — і створимо оголошення в приватному чаті.",
            reply_markup=kb.prompt_kb(runtime.bot_username, chat.id, thread_id),
            message_thread_id=thread_id,
            disable_notification=True,
        )
        runtime.prompts[key] = {"message_id": prompt.message_id, "ts": now_ts}
    except Exception as e:
        logger.warning("prompt failed chat=%s thread=%s: %s", chat.id, thread_id, e)


# ---------------------------------------------------------------- admin

def _is_admin(message: Message) -> bool:
    return bool(config.ADMIN_ID) and message.from_user and message.from_user.id == config.ADMIN_ID


@router.message(Command("version"))
async def cmd_version(message: Message):
    await message.answer(
        f"🤖 <b>Барахолка v2</b>\nВерсія: <code>{config.CODE_VERSION}</code>"
    )


@router.message(Command("chatid"))
async def cmd_chatid(message: Message):
    if message.chat.type == "private" and not _is_admin(message):
        return
    lines = [f"chat_id: <code>{message.chat.id}</code>", f"type: {message.chat.type}"]
    if message.chat.title:
        lines.append(f"назва: {message.chat.title}")
    if message.message_thread_id:
        lines.append(f"thread_id: <code>{message.message_thread_id}</code>")
    await message.answer("\n".join(lines),
                         message_thread_id=message.message_thread_id)


@router.message(Command("scan"))
async def cmd_scan(message: Message, bot: Bot):
    if message.chat.type == "private" and not _is_admin(message):
        return
    if not _is_admin(message):
        return
    if not config.GROUP_CHAT_ID:
        await message.answer("❌ GROUP_CHAT_ID не заданий у змінних середовища.")
        return
    try:
        chat, rows = await scan_topics(bot, config.GROUP_CHAT_ID)
    except Exception as e:
        await message.answer(
            f"❌ Не вдалося просканувати: <code>{e}</code>\n\n"
            "Бот має бути адміном групи з правом «Керувати темами»."
        )
        return
    mapped = [r for r in rows if r["category_key"]]
    lines = "\n".join(
        f"{r['thread_id']} — {r['name']} [{CATEGORY_TITLE.get(r['category_key'], '—')}]"
        for r in rows
    )
    await message.answer(
        f"✅ Група <code>{chat.id}</code>: гілок {len(rows)}, з категорією {len(mapped)}.\n\n{lines}"
    )


@router.message(Command("topics"))
async def cmd_topics(message: Message, bot: Bot):
    if message.chat.type == "private" and not _is_admin(message):
        return
    if not _is_admin(message):
        return
    if not config.GROUP_CHAT_ID:
        await message.answer("❌ GROUP_CHAT_ID не заданий.")
        return
    try:
        chat = await bot.get_chat(config.GROUP_CHAT_ID)
    except Exception as e:
        await message.answer(f"❌ Не бачу групу: <code>{e}</code>")
        return
    rows = await db.get_topics(chat.id)
    if not rows:
        await message.answer("Мапа порожня. Виконайте /scan.")
        return
    lines = "\n".join(
        f"{row['thread_id']} — {row['name']} [{CATEGORY_TITLE.get(row['category_key'], '—')}]"
        for row in rows
    )
    await message.answer(f"📋 Гілки групи <code>{chat.id}</code>:\n{lines}")
