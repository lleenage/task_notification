from aiogram import Bot
from typing import Optional
from dishka import FromDishka

from task_notification.core.config import settings
from task_notification.core.logger import get_logger, log
from task_notification.schemas.notification import NotificationType

logger = get_logger(__name__)


class TelegramNotificationService:

    def __init__(self, bot: FromDishka[Bot]):
        self._bot = bot

    @log(logger)
    async def send_notification(
            self,
            telegram_id: int,
            task_title: str,
            task_description: str,
            event_type: str,
            task_status: str | None,
            task_priority: str | None,
            task_id: int,
    ) -> bool:
        """Отправить уведомление в Telegram."""
        try:
            message = self._format_telegram_message(
                task_title=task_title,
                task_description=task_description,
                event_type=event_type,
                task_status=task_status,
                task_priority=task_priority,
                task_id=task_id
            )
            
            await self._bot.send_message(
                chat_id=telegram_id,
                text=message,
                parse_mode="Markdown"
            )
            logger.info(f"Уведомление отправлено пользователю {telegram_id}")
            return True
        except Exception as e:
            logger.error(f"Ошибка отправки в Telegram для {telegram_id}: {e}")
            return False
        
    def _format_telegram_message(
        self,
        task_title: str,
        task_description: str,
        event_type: str | NotificationType,
        task_status: Optional[str],
        task_priority: Optional[str],
        task_id: int
    ) -> str:
        """Форматировать сообщение для Telegram (Markdown)."""
        event_labels = {
            NotificationType.TASK_CREATED: "📝 Новая задача создана",
            NotificationType.TASK_UPDATED: "✏️ Задача обновлена",
            NotificationType.TASK_ASSIGNED: "👤 Задача назначена",
            NotificationType.TASK_STATUS_CHANGED: "🔄 Статус задачи изменён",
            NotificationType.TASK_DELETED: "🗑️ Задача удалена",
        }

        event_key = str(event_type).lower()

        try:
            enum_value = NotificationType(event_key)
            label = event_labels.get(enum_value)
        except ValueError:
            # Если такой тип неизвестен, генерируем на лету
            clean_name = event_key.replace("_", " ").title()
            label = f"Задача: {clean_name}"

        if not label:
            label = f"Событие: {event_key}"

        status_emoji = {
            "todo": "🟡",
            "in_progress": "🔵",
            "done": "🟢",
            "blocked": "🔴"
        }.get(task_status, "❓")

        priority_emoji = {
            "low": "⬇️",
            "medium": "➡️",
            "high": "⬆️",
            "critical": "❗"
        }.get(task_priority, "❓")

        formatted_description = task_description.replace("\n", "\n> ")

        parts = [
            f"{status_emoji} *{label}*",
            "",
            f"*ID задачи:* #{task_id}",
            f"*Название:* {task_title}",
            "",
            "*Описание:*",
            f"> {formatted_description}",
            ""
        ]

        if task_status:
            parts.append(f"*Статус:* {status_emoji} {task_status}")
        if task_priority:
            parts.append(f"*Приоритет:* {priority_emoji} {task_priority}")

        parts.extend([
            "",
            "---",
            "_Отправлено автоматически — Task Manager Notification System_"
        ])

        return "\n".join(parts)