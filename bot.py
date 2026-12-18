"""«Yosh iste’dodlar — Sherobod 2027» Telegram botining asosiy ishga tushirish fayli."""

import asyncio
import logging
import sys

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import (
    BotCommand,
    BotCommandScopeAllGroupChats,
    BotCommandScopeAllPrivateChats,
    BotCommandScopeChat,
)

from config import ADMIN_IDS, BOT_TOKEN
import database as db
import handlers_admin
import handlers_user


async def _configure_commands(bot: Bot) -> None:
    await bot.set_my_commands(
        [
            BotCommand(command="start", description="Botni ishga tushirish"),
            BotCommand(command="myid", description="Mening Telegram ID raqamim"),
        ],
        scope=BotCommandScopeAllPrivateChats(),
    )
    await bot.set_my_commands(
        [
            BotCommand(command="bindgroup", description="Guruhni majburiy obunaga ulash"),
        ],
        scope=BotCommandScopeAllGroupChats(),
    )

    jury_cmds = [
        BotCommand(command="start", description="Asosiy menyu"),
        BotCommand(command="hakam", description="Hakamlar paneli (ishlarni baholash)"),
        BotCommand(command="statistika", description="Umumiy statistika va faol maktablar"),
        BotCommand(command="top", description="Eng ko‘p ish yuborganlar va eng yuqori ballar"),
        BotCommand(command="myid", description="Mening Telegram ID raqamim"),
    ]
    for row in db.list_jury():
        jid = int(row["tg_id"])
        if jid in ADMIN_IDS:
            continue
        try:
            await bot.set_my_commands(jury_cmds, scope=BotCommandScopeChat(chat_id=jid))
        except Exception:
            pass

    admin_cmds = [
        BotCommand(command="start", description="Asosiy menyu"),
        BotCommand(command="admin", description="Bosh admin paneli"),
        BotCommand(command="statistika", description="Umumiy statistika va faol maktablar"),
        BotCommand(command="top", description="Eng ko‘p ish yuborganlar va eng yuqori ballar"),
        BotCommand(command="hakam", description="Hakamlar paneli (baholash)"),
        BotCommand(command="myid", description="Mening Telegram ID raqamim"),
    ]
    for admin_id in ADMIN_IDS:
        try:
            await bot.set_my_commands(admin_cmds, scope=BotCommandScopeChat(chat_id=admin_id))
        except Exception:
            pass


async def main() -> None:
    if not BOT_TOKEN or "BU_YERGA" in BOT_TOKEN:
        print("XATO: .env faylida BOT_TOKEN ko‘rsatilmagan! Avval .env faylini yarating.")
        sys.exit(1)

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )
    db.init_db()

    bot = Bot(
        token=BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    await _configure_commands(bot)

    dp = Dispatcher(storage=MemoryStorage())
    dp.include_router(handlers_user.router)
    dp.include_router(handlers_admin.router)

    logging.info("«Yosh iste’dodlar — Sherobod 2027» boti ishga tushdi...")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
