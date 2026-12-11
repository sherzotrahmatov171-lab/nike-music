from __future__ import annotations

import asyncio
import logging

from aiogram import Bot, Dispatcher

from bot.config import load_config
from bot.handlers import media, music, start


async def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )
    config = load_config()
    bot = Bot(token=config.bot_token)
    dp = Dispatcher()

    dp["config"] = config
    dp.include_router(start.router)
    dp.include_router(media.router)
    dp.include_router(music.router)

    logging.info("Musiqa bot ishga tushdi...")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
