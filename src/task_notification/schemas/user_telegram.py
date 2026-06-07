from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, ConfigDict


class BaseUserTelegram(BaseModel):
    """Базовая схема телеграм пользователя."""

    model_config = ConfigDict(from_attributes=True)

    email: str
    telegram_id: str
    telegram_username: Optional[str] = None

class CreateUserTelegram(BaseUserTelegram):

    registered_at: Optional[datetime]

class UserTelegramSchema(BaseUserTelegram):

    registered_at: Optional[datetime]