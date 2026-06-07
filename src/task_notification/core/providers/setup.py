from aiogram import Bot
from typing import AsyncIterator
from faststream.rabbit import RabbitBroker
from dishka import Provider, Scope, make_async_container, make_container, provide

from task_notification.core.config import settings
from task_notification.core.providers.config_provider import ConfigProvider
from task_notification.domain.metrics.use_case import GetNotificationsMetricsUseCase
from task_notification.domain.use_cases.create_notification import CreateNotificationUseCase
from task_notification.domain.use_cases.get_notification_by_id import GetNotificationByIdUseCase
from task_notification.domain.use_cases.get_notifications import GetNotificationsUseCase
from task_notification.domain.use_cases.send_pending_notifications import SendPendingNotificationsUseCase
from task_notification.domain.use_cases.update_notification_status import UpdateNotificationStatusUseCase
from task_notification.domain.use_cases.telegram_registration import TelegramRegistrationUseCase
from task_notification.infrastructure.email.email_service import EmailService
from task_notification.infrastructure.telegram_bot.telegram_notification_service import TelegramNotificationService
from task_notification.infrastructure.postgres.database import Database
from task_notification.infrastructure.postgres.repository import NotificationRepository, UserTelegramRepository
from task_notification.infrastructure.rabbitmq.rabbit_broker import create_rabbit_broker


# Config container для RabbitMQ
config_container = make_container(ConfigProvider())


class InfrastructureProvider(Provider):
    scope = Scope.APP

    @provide
    async def get_rabbit_broker(self) -> RabbitBroker:
        broker = create_rabbit_broker()
        await broker.start()  # Инициализация при создании контейнера
        return broker
    
    @provide
    def get_database(self) -> Database:
        return Database(settings.postgres_url)

    @provide
    def get_telegram_bot(self) -> Bot:
        """Предоставление экземпляра Telegram бота."""
        return Bot(token=settings.BOT_TOKEN)

class RepositoryProvider(Provider):
    scope = Scope.REQUEST

    @provide
    def get_user_telegram_repository(self) -> UserTelegramRepository:
        return UserTelegramRepository()
    
    @provide
    def get_notification_repository(self) -> NotificationRepository:
        return NotificationRepository()


class ServiceProvider(Provider):
    scope = Scope.REQUEST

    @provide
    def get_email_service(self) -> EmailService:
        return EmailService()
    
    @provide
    def get_telegram_service(self, bot: Bot) -> TelegramNotificationService:
        return TelegramNotificationService(bot)


class UseCaseProvider(Provider):
    scope = Scope.REQUEST

    @provide
    def get_telegram_registration_use_case(
        self,
        database: Database,
        repository: UserTelegramRepository,
    ) -> TelegramRegistrationUseCase:
        return TelegramRegistrationUseCase(database, repository)

    @provide
    def get_create_notification(
        self,
        database: Database,
        repository: NotificationRepository,
    ) -> CreateNotificationUseCase:
        return CreateNotificationUseCase(database, repository)

    @provide
    def get_get_notification_by_id(
        self,
        database: Database,
        repository: NotificationRepository,
    ) -> GetNotificationByIdUseCase:
        return GetNotificationByIdUseCase(database, repository)

    @provide
    def get_update_notification_status(
        self,
        database: Database,
        repository: NotificationRepository,
    ) -> UpdateNotificationStatusUseCase:
        return UpdateNotificationStatusUseCase(database, repository)

    @provide
    def get_get_notifications(
        self,
        database: Database,
        repository: NotificationRepository,
    ) -> GetNotificationsUseCase:
        return GetNotificationsUseCase(database, repository)


    @provide
    def get_send_pending_notifications(
        self,
        database: Database,
        repository: NotificationRepository,
        user_repository: UserTelegramRepository,
        email_service: EmailService,
        telegram_service: TelegramNotificationService,
    ) -> SendPendingNotificationsUseCase:
        return SendPendingNotificationsUseCase(database, repository, user_repository, email_service, telegram_service)


class MetricsProvider(Provider):
    scope = Scope.REQUEST

    @provide
    def get_notifications_metrics(
        self,
        database: Database,
        repository: NotificationRepository,
    ) -> GetNotificationsMetricsUseCase:
        return GetNotificationsMetricsUseCase(database, repository)


container = make_async_container(
    InfrastructureProvider(),
    RepositoryProvider(),
    ServiceProvider(),
    UseCaseProvider(),
    MetricsProvider(),
)
