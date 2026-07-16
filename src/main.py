"""
Каркас Telegram-бота для расшифровки голосовых сообщений (Шаг 2).
Обрабатывает бизнес-сообщения с голосовыми заметками и отправляет мгновенный ответ-заглушку.
"""

import logging
import os
import asyncio

from aiogram import Bot, Dispatcher, F
from aiogram.types import Message
from dotenv import load_dotenv

# Настройка логирования (только один раз!)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


async def handle_voice_message(message: Message) -> None:
    """
    Хендлер для обработки бизнес-сообщений с голосовыми заметками.
    """
    # 1. Получаем ID бизнес-соединения
    business_connection_id = message.business_connection_id

    if not business_connection_id:
        logger.warning(
            "business_connection_id отсутствует. "
            "Возможно, сообщение пришло в обычный чат с ботом, а не через Business API."
        )
        return

    logger.info(
        f"Получено голосовое от {message.from_user.username or message.from_user.id} "
        f"(chat: {message.chat.id}, connection: {business_connection_id})"
    )

    # 2. Отправляем ответ ЯВНО через message.bot.send_message
    # Это гарантирует отсутствие конфликта аргументов
    try:
        await message.bot.send_message(
            chat_id=message.chat.id,
            text="🤖: Принято",
            business_connection_id=business_connection_id,
        )
        logger.info(f"✅ Ответ успешно отправлен в чат {message.chat.id}")

    except Exception as exc:
        logger.error(f"❌ Не удалось отправить ответ в чат {message.chat.id}: {exc}")


async def main() -> None:
    """Точка входа в приложение."""
    load_dotenv()

    bot_token = os.environ.get("TELEGRAM_BOT_TOKEN")
    if not bot_token:
        raise ValueError(
            "TELEGRAM_BOT_TOKEN не найден в переменных окружения. "
            "Создайте .env файл с токеном от @BotFather."
        )

    logger.info("Инициализация бота...")

    # Создаем экземпляры
    bot = Bot(token=bot_token)
    dp = Dispatcher()

    # Регистрация хендлера.
    # F.voice — это встроенный фильтр aiogram, который проверяет,
    # что поле voice в сообщении не равно None.
    dp.business_message.register(handle_voice_message, F.voice)

    logger.info("Запуск polling...")
    try:
        # allowed_updates можно не указывать явно, aiogram сам запросит
        # только те обновления, на которые зарегистрированы хендлеры.
        # Но если хотите явно: allowed_updates=["message", "business_message"]
        await dp.start_polling(bot)
    finally:
        await bot.session.close()
        logger.info("Бот остановлен.")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Бот остановлен пользователем (Ctrl+C).")
    except Exception as exc:
        logger.error(f"Критическая ошибка: {exc}", exc_info=True)