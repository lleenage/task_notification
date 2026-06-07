from aiogram import F, Router
from aiogram.types import Message
from dishka import FromDishka
from email_validator import validate_email, EmailNotValidError

from task_notification.core.logger import get_logger, log
from task_notification.domain.use_cases.telegram_registration import TelegramRegistrationUseCase
from task_notification.core.exceptions.notifications import NotificationNotFoundException
logger = get_logger(__name__)

telegram_router = Router()


@log(logger)
@telegram_router.message(F.text == "/start")
async def start_handler(msg: Message):
    user_id = msg.from_user.id
    username = msg.from_user.username or "не указано"
    logger.info(f"Пользователь {user_id} (@{username}) запустил бота.")
    welcome_text = (
        "👋 Привет! Я бот уведомлений Task Service.\n\n"
        "Команды:\n"
        "/start — показать это сообщение\n"
        "/register email@example.com — привязать email к этому аккаунту\n\n"
    )
    await msg.answer(welcome_text)


@log(logger)
@telegram_router.message(F.text.startswith("/register"))
async def register_handler(msg: Message, registration_service: FromDishka[TelegramRegistrationUseCase]):
    user_id = msg.from_user.id
    username = msg.from_user.username

    # Извлекаем email из команды
    parts = msg.text.split()
    if len(parts) != 2:
        await msg.answer("❌ Неверный формат команды. Используйте: /register email@example.com")
        return
    
    email = parts[1].strip()

    try:
        valid = validate_email(email)
        email = valid.email  # Нормализованный email
    except EmailNotValidError as e:
        await msg.answer(f"❌ Неверный формат email: {str(e)}")
        return
    logger.info(f"Пользователь {user_id} пытается привязать email: {email}")

    try:
        # Используем сервис для регистрации
        success = await registration_service.register_user(
            email=email,
            telegram_id=user_id,
            username=username
        )

        if success:
            await msg.answer(
                f"✅ Email `{email}` успешно привязан к вашему Telegram‑аккаунту!\n"
                f"Теперь вы будете получать уведомления в Telegram.",
                parse_mode="Markdown"
            )
        else:
            await msg.answer(
                f"❌ Не удалось привязать email `{email}`.\n"
                f"Возможно, этот email не зарегистрирован в системе или уже привязан к другому аккаунту.",
                parse_mode="Markdown"
            )
    except NotificationNotFoundException as e:
        logger.error(f"Пользователь не найден: {e}")
        await msg.answer("❌ Пользователь не найден в системе.")
    except Exception as e:
        logger.exception(f"Неожиданная ошибка при регистрации пользователя {user_id}: {e}")
        await msg.answer("❌ Произошла ошибка при обработке запроса. Попробуйте позже.")