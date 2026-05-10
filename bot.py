import asyncio
import logging
import os
import ssl
import sys

import aiohttp
from aiogram import Bot, Dispatcher
from aiogram.types import Update
from aiogram.client.default import DefaultBotProperties
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage

from database import init_db
import session_state
import student_buttons_state
from handlers import start, exam, stats, errors_favorites, propose, admin, feedback, contributions, faq, modes_and_leaderboard

TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
if not TOKEN:
    print("ERROR: TELEGRAM_BOT_TOKEN is not set!", file=sys.stderr)
    sys.exit(1)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    stream=sys.stdout,
)
logger = logging.getLogger(__name__)


def _build_dispatcher() -> tuple:
    # Bypass SSL verification (fixes the certificate verify failed error)
    ssl_context = ssl.create_default_context()
    ssl_context.check_hostname = False
    ssl_context.verify_mode = ssl.CERT_NONE
    session = AiohttpSession()
    session._connector_type = aiohttp.TCPConnector
    session._connector_init = {"ssl": ssl_context}

    bot = Bot(
        token=TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
        session=session,
    )
    storage = MemoryStorage()
    dp = Dispatcher(storage=storage)
    dp.include_router(start.router)
    dp.include_router(exam.router)
    dp.include_router(stats.router)
    dp.include_router(errors_favorites.router)
    dp.include_router(propose.router)
    dp.include_router(contributions.router)
    dp.include_router(feedback.router)
    dp.include_router(faq.router)
    dp.include_router(modes_and_leaderboard.router)
    dp.include_router(admin.router)
    return bot, dp


async def _run_once():
    """Start polling — exits on clean stop or raises on network error."""
    bot, dp = _build_dispatcher()
    try:
        await bot.delete_webhook(drop_pending_updates=True)
        await dp.start_polling(bot, handle_signals=False)
    finally:
        await bot.session.close()


async def main():
    logger.info("Initializing database...")
    await init_db()
    logger.info("Database ready.")
    await session_state.load_from_db()
    logger.info("Session state loaded.")
    await student_buttons_state.load_from_db()
    logger.info("Student buttons state loaded.")

    backoff = 5
    max_backoff = 120

    while True:
        try:
            logger.info("Starting bot polling...")
            await _run_once()
            logger.info("Polling stopped cleanly — restarting immediately.")
            backoff = 5
        except asyncio.CancelledError:
            logger.info("Bot cancelled — shutting down.")
            break
        except Exception as exc:
            logger.error(
                "Bot crashed: %s — reconnecting in %ds...",
                exc, backoff
            )
            await asyncio.sleep(backoff)
            backoff = min(backoff * 2, max_backoff)


if __name__ == "__main__":
    asyncio.run(main())
