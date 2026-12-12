import asyncio
import logging
import sys

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import BotCommand

import config
import db
import runtime
from handlers_group import router as group_router
from handlers_group import scan_topics
from handlers_user import router as user_router

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(name)s %(levelname)s %(message)s",
)
logger = logging.getLogger("v2")


async def main():
    if not config.BOT_TOKEN:
        logger.error(
            "TOKEN не заданий. Додайте змінну TOKEN у Railway (токен від @BotFather)."
        )
        sys.exit(1)

    await db.init_db()

    bot = Bot(
        token=config.BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    me = await bot.get_me()
    runtime.bot_username = me.username or ""
    runtime.bot_id = me.id
    logger.info(
        "Bot @%s (id=%s) started, version=%s, test_mode=%s",
        runtime.bot_username, runtime.bot_id, config.CODE_VERSION, config.TEST_MODE,
    )
    logger.info("DB_PATH=%s", config.DB_PATH)

    if config.GROUP_CHAT_ID:
        try:
            chat, rows = await scan_topics(bot, config.GROUP_CHAT_ID)
            mapped = sum(1 for row in rows if row["category_key"])
            logger.info(
                "Startup scan: chat=%s topics=%s mapped=%s", chat.id, len(rows), mapped
            )
        except Exception as e:
            logger.warning("Startup scan failed: %s", e)
    else:
        logger.warning("GROUP_CHAT_ID не заданий — публікація і модерація вимкнені")

    dp = Dispatcher(storage=MemoryStorage())
    dp.include_router(user_router)
    dp.include_router(group_router)

    await bot.set_my_commands(
        [
            BotCommand(command="start", description="Головне меню"),
            BotCommand(command="cancel", description="Скасувати створення"),
            BotCommand(command="version", description="Версія бота"),
        ]
    )
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logger.info("Stopped")
