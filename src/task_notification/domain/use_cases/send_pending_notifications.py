"""Use case для отправки pending уведомлений."""

import json
from typing import Optional

from task_notification.core.exceptions.notifications import NotificationSendError
from task_notification.core.logger import get_logger, log
from task_notification.infrastructure.email.email_service import EmailService
from task_notification.infrastructure.telegram_bot.telegram_notification_service import TelegramNotificationService
from task_notification.infrastructure.postgres.database import Database
from task_notification.infrastructure.postgres.repository import NotificationRepository, UserTelegramRepository
from task_notification.schemas.notification import NotificationSchema, NotificationStatus

logger = get_logger(__name__)


class SendPendingNotificationsUseCase:
    """Use case для отправки всех pending уведомлений."""

    def __init__(
        self,
        database: Database,
        repository: NotificationRepository,
        user_repository: UserTelegramRepository,
        email_service: EmailService,
        telegram_service: TelegramNotificationService,
    ):
        self._database = database
        self._repository = repository
        self._user_repository = user_repository
        self._email_service = email_service
        self._telegram_service = telegram_service

    @log(logger)
    async def execute(self) -> dict:
        """Получить все pending уведомления и отправить их."""
        async with self._database.session() as session:
            pending = await self._repository.get_pending_notifications(session, limit=100)

        if not pending:
            logger.info("No pending notifications to send")
            return {"sent": 0, "failed": 0}
        
        emails = [n.recipient for n in pending]
        async with self._database.session() as session:
            users = await self._user_repository.get_users_by_emails(session, emails)
            self.email_to_telegram = {user.email: user.telegram_id for user in users}

        logger.info(f"Found {len(pending)} pending notifications")

        sent_count = 0
        failed_count = 0

        for notification in pending:
            try:
                await self._send_notification(notification)
                
                async with self._database.session() as session:
                    await self._repository.update_notification_status(
                        session,
                        notification.id,
                        NotificationStatus.SENT,
                    )
                
                sent_count += 1
                logger.info(f"Notification {notification.id} sent successfully")

            except Exception as e:
                failed_count += 1
                error_msg = str(e)
                logger.error(f"Failed to send notification {notification.id}: {error_msg}")

                try:
                    async with self._database.session() as session:
                        await self._repository.update_notification_status(
                            session,
                            notification.id,
                            NotificationStatus.FAILED,
                            error_message=error_msg,
                        )
                except Exception:
                    logger.exception(f"Failed to update notification {notification.id} status")

        logger.info(f"Sent {sent_count} notifications, {failed_count} failed")
        return {"sent": sent_count, "failed": failed_count}

    async def _send_notification(self, notification: NotificationSchema) -> None:
        """Отправить одно уведомление."""
        try:
            message_data = json.loads(notification.message)
        except json.JSONDecodeError:
            message_data = {}

        email = notification.recipient
        task_title = message_data.get("task_title", "Unknown Task")
        task_description = message_data.get("task_description", "No description provided")
        event_type = message_data.get("event_type", notification.notification_type)
        task_status = message_data.get("status")
        task_priority = message_data.get("priority")
        task_id = notification.task_id or 0
        notification_channel = notification.notification_channel

        telegram_id = self.email_to_telegram.get(email)

        if notification_channel in ["email", "both"]:
            try:
                await self._email_service.send_task_notification(
                    recipient=email,
                    task_id=task_id,
                    task_title=task_title,
                    task_description=task_description,
                    event_type=event_type,
                    task_status=task_status,
                    task_priority=task_priority,
                )
            except Exception as e:
                # Если почта не ушла, не прерываем весь процесс, логируем и идем дальше
                logger.warning(f"Failed to send email to {email}: {e}")

        if notification_channel in ["telegram", "both"] and telegram_id is not None:
            try:
                await self._telegram_service.send_notification(
                    telegram_id=telegram_id,
                    task_title=task_title,
                    task_description=task_description,
                    event_type=event_type,
                    task_status=task_status,
                    task_priority=task_priority,
                    task_id=task_id,
                )
                logger.info(f"Telegram notification sent to {telegram_id}")
            except Exception as e:
                logger.error(f"Failed to send TG notification to {telegram_id}: {e}")