from typing import Optional
from dishka import FromDishka

from task_notification.infrastructure.postgres.database import Database
from task_notification.infrastructure.postgres.models import UserTelegram
from task_notification.infrastructure.postgres.repository import UserTelegramRepository
from task_notification.schemas.user_telegram import CreateUserTelegram, UserTelegramSchema
from task_notification.core.logger import get_logger, log

logger = get_logger(__name__)


class TelegramRegistrationUseCase:
    """Use case для регистрции в телеграм боте."""

    def __init__(
            self,
            database: FromDishka[Database],
            repository: FromDishka[UserTelegramRepository]
    ):
        self._database = database
        self._repository = repository
        
    @log(logger)
    async def register_user(
        self,
        email: str,
        telegram_id: int,
        username: Optional[str] = None
    ) -> bool:
        """Привязать email к Telegram ID."""
        try:
            async with self._database.session() as session:
                existing_user = await self._repository.get_by_email(session, email)
                if existing_user:
                    # Проверяем, не тот же ли это Telegram ID
                    if existing_user.telegram_id == telegram_id:
                        logger.info(f"Email {email} уже привязан к этому Telegram ID")
                        return True
                    else:
                        logger.warning(f"Email {email} уже привязан к другому Telegram ID {existing_user.telegram_id}")
                        return False
                
                user_telegram = CreateUserTelegram(
                    email=email,
                    telegram_id=telegram_id,
                    telegram_username=username
                )

                await self._repository.create(session, user_telegram)
                logger.info(f"Привязан email {email} к Telegram ID {telegram_id}")
                return True
        except Exception as e:
            logger.error(f"Ошибка регистрации пользователя: {e}")
            return False