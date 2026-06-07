import asyncio
from aiogram import Bot
from uvicorn import Config, Server

from task_notification.app import create_app, create_telegram_bot
from task_notification.core.config import settings
from task_notification.core.logger import get_logger, setup_logging
from task_notification.core.providers.setup import container

setup_logging()
logger = get_logger(__name__)

app = create_app()


async def run_server():
    """Запуск FastAPI сервера через Uvicorn."""
    logger.info("Starting FastAPI server...")

    config = Config(
        app,
        host="0.0.0.0",
        port=settings.PORT,
    )
    server = Server(config)
    await server.serve()

async def main():
    logger.info("Starting Task Notification Service...")
    bot = await container.get(Bot)

    server_task = asyncio.create_task(run_server())
    bot_task = asyncio.create_task(create_telegram_bot(bot))

    try:
        # Ждём завершения любой из задач (если одна упала)
        await asyncio.wait(
            [server_task, bot_task],
            return_when=asyncio.FIRST_COMPLETED
        )
    except Exception as e:
        logger.error(f"Critical error in main loop: {e}")
        raise
    finally:
        # Принудительно останавливаем обе задачи при завершении
        server_task.cancel()
        bot_task.cancel()
        await asyncio.gather(server_task, bot_task, return_exceptions=True)


if __name__ == "__main__":
    asyncio.run(main())