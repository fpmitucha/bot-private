"""Main bot entry point."""
import asyncio
import logging
import sys

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage

from utils.config import config
from database.database import init_db
from bot.middlewares.database import DatabaseMiddleware

# Import handlers
from bot.handlers import start, cabinet, clients, mailing, userbot, settings, payments

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger(__name__)


async def main():
    """Main bot function."""
    # Check required config
    if not config.BOT_TOKEN:
        logger.error("BOT_TOKEN is not set in environment variables!")
        sys.exit(1)
    
    logger.info("Starting bot...")
    
    # Initialize database
    try:
        await init_db()
        logger.info("Database initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize database: {e}")
        sys.exit(1)
    
    # Initialize bot and dispatcher
    bot = Bot(
        token=config.BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML)
    )
    
    dp = Dispatcher(storage=MemoryStorage())
    
    # Register middleware
    dp.message.middleware(DatabaseMiddleware())
    dp.callback_query.middleware(DatabaseMiddleware())
    
    # Register routers
    dp.include_router(start.router)
    dp.include_router(cabinet.router)
    dp.include_router(clients.router)
    dp.include_router(mailing.router)
    dp.include_router(userbot.router)
    dp.include_router(settings.router)
    dp.include_router(payments.router)
    
    # Start background tasks
    from services.tasks import start_background_tasks
    scheduler = start_background_tasks(bot)
    logger.info("Background tasks started")
    
    # Start polling
    try:
        logger.info("Bot started successfully! Press Ctrl+C to stop.")
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    except KeyboardInterrupt:
        logger.info("Bot stopped by user")
    except Exception as e:
        logger.error(f"Bot error: {e}")
    finally:
        await bot.session.close()
        logger.info("Bot stopped")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Program terminated by user")

