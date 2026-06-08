import asyncio
from aiogram import Bot
from uvicorn import Config, Server

from task_notification.app import create_app, create_telegram_bot
from task_notification.core.config import settings
from task_notification.core.logger import get_logger, setup_logging
from task_notification.core.providers.setup import container

setup_logging()
logger = get_logger(__name__)

async def run_server(app):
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
    try:
        app = create_app()
        logger.info("✅ App created successfully.")

        logger.info("🤖 Resolving Bot instance from DI container...")
        bot = await container.get(Bot)
        logger.info(f"✅ Bot instance ready: {await bot.get_me()}")

        server_task = asyncio.create_task(run_server(app))

        bot_task = asyncio.create_task(create_telegram_bot(bot))

        logger.info("⏳ Services are running. Waiting for termination signal...")

        done, pending = await asyncio.wait(
            [server_task, bot_task],
            return_when=asyncio.FIRST_EXCEPTION
        )

        # Если какая-то задача упала с ошибкой, логируем её и поднимаем выше
        for task in done:
            exc = task.exception()
            if exc:
                logger.critical(f"💥 One of the services crashed: {exc}", exc_info=True)
                # Принудительно останавливаем вторую задачу
                for p in pending:
                    p.cancel()
                raise exc
            
    except KeyboardInterrupt:
        logger.info("🛑 Shutdown requested by user.")
    except Exception as e:
        logger.critical(f"💥 Critical error in main loop: {e}", exc_info=True)
        raise
    finally:
        logger.info("🧹 Cleaning up resources...")
        server_task.cancel()
        bot_task.cancel()
        await asyncio.gather(server_task, bot_task, return_exceptions=True)

if __name__ == "__main__":
    asyncio.run(main())