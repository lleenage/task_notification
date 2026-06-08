from aiogram import F
from aiogram.dispatcher.router import Router

from aiogram.types import Message
from dishka import FromDishka
from email_validator import validate_email, EmailNotValidError
from dishka.integrations.aiogram import inject

from task_notification.core.logger import get_logger, log
from task_notification.domain.use_cases.telegram_registration import TelegramRegistrationUseCase


logger = get_logger(__name__)

telegram_router = Router()


@log(logger)
@telegram_router.message(F.text == "/start")
async def start_handler(msg: Message):
    user_id = msg.from_user.id
    username = msg.from_user.username or "не указано"
    logger.info(f"Пользователь {user_id} (@{username}) запустил бота.")
    welcome_text = (
        f"👋 Привет, @{username}! Я бот уведомлений Task Notification.\n\n"
        f"Я помогу тебе получать уведомления о задачах не только на почту, но и прямо сюда, в Telegram.\n\n"
        f"📧 Чтобы привязать свой email к этому аккаунту, используй команду:\n"
        f"`/register email@example.com`\n\n"
        f"После привязки ты сможешь выбирать, куда получать уведомления: на почту, в Telegram или в оба канала."
    )
    await msg.answer(welcome_text)

@log(logger)
@telegram_router.message(F.text.startswith("/register"))
@inject
async def register_handler(
    msg: Message,
    get_telegram_registration: FromDishka[TelegramRegistrationUseCase]
):
    user_id = msg.from_user.id
    username = msg.from_user.username

    parts = msg.text.split()
    if len(parts) != 2:
        await msg.answer("❌ Неверный формат команды. Используйте: /register email@example.com")
        return
    
    email = parts[1].strip().lower()

    try:
        valid = validate_email(email)
        email = valid.email
    except EmailNotValidError as e:
        await msg.answer(f"❌ Неверный формат email: {str(e)}")
        return
    logger.info(f"Пользователь {user_id} пытается привязать email: {email}")

    try:        
        success = await get_telegram_registration.register_user(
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
    except Exception as e:
        logger.exception(f"💥 Критическая ошибка регистрации: {e}")
        await msg.answer("💥 Произошла внутренняя ошибка сервера. Попробуйте позже.")