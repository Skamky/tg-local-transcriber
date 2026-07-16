"""
Каркас Telegram-бота для расшифровки голосовых сообщений (Шаг 2).
Обрабатывает бизнес-сообщения с голосовыми заметками и отправляет мгновенный ответ-заглушку.
"""

import logging
import os

from aiogram import Bot, Dispatcher
from aiogram.filters import BaseFilter
from aiogram.types import Update, Message
from dotenv import load_dotenv


# Настройка логирования
logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


class VoiceContentFilter(BaseFilter):
    """Фильтр, который проверяет, содержит ли сообщение голосовую заметку."""

    def __init__(self):
        logger.debug(BaseFilter)
        pass

    async def __call__(self, message: Message) -> bool:
        """Проверяет наличие голосовой заметки в сообщении."""
        return message.voice is not None


# Экземпляр бота и диспетчера (инициализируются в main)
bot: Bot | None = None
dp: Dispatcher | None = None


async def send_acknowledgment(
    message: Message,
) -> None:
    """
    Отправляет мгновенный ответ-заглушку на полученное голосовое сообщение.

    Критически важно: business_connection_id передаётся явно, чтобы ответ
    дошёл до личного чата пользователя через Telegram Business API.

    Args:
        message: Входящее сообщение с голосовой заметкой.
    """
    business_connection_id = message.business_connection_id
    if not business_connection_id:
        logger.warning(
            "business_connection_id отсутствует, ответ не может быть отправлен."
        )
        return

    try:
        await message.answer(
            text="🤖: Принято",
            business_connection_id=business_connection_id,
        )
        logger.info(
            f"Ответ отправлен в чат {message.chat.id} "
            f"(connection: {business_connection_id})"
        )
    except Exception as exc:
        logger.error(
            f"Не удалось отправить ответ в чат {message.chat.id}: {exc}"
        )


async def on_business_message_debug(message: Message) -> bool:
    """
    Debug-хендлер для отлова ВСЕХ бизнес-сообщений.
    Позволяет проверить, доходят ли вообще обновления до бота.
    Возвращает True, чтобы остановить propagation и не дублировать обработку.
    """
    logger.debug(
        f"DEBUG: Поймлено business_message! Content: {message.content_type}, "
        f"Voice: {message.voice is not None}, "
        f"from: {message.from_user.username or message.from_user.id}, "
        f"chat: {message.chat.id}"
    )
    # # Лгируем сырые данные для отладки
    # raw_data = message.model_dump_json(exclude_none=True)[:300]
    # logger.info(f"DEBUG RAW: {raw_data}...")
    return True


async def on_business_message(message: Message) -> None:
    """
    Хендлер для обработки бизнес-сообщений с голосовыми заметками.

    Args:
        message: Входящее бизнес-сообщение.
    """
    logger.info(
        f"RAW UPDATE: {message.model_dump_json(exclude_none=True)[:200]}..."
    )
    logger.info(
        f"Получено бизнес-сообщение от {message.from_user.username or message.from_user.id}, "
        f"business_connection_id: {message.business_connection_id}"
    )

    # Проверяем, что это голосовое сообщение
    if message.voice is not None:
        logger.info(
            f"Обнаружена голосовая заметка от {message.from_user.username or message.from_user.id}. "
            f"Отправляем ответ-заглушку."
        )
        await send_acknowledgment(message)
    else:
        logger.debug(
            f"Сообщение не содержит голосовой заметки, игнорируем. "
            f"Тип контента: {message.content_type}"
        )


def setup_logging() -> None:
    """Настройка логирования на уровне приложения."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )


async def on_startup(dispatcher: Dispatcher, bot: Bot) -> None:
    """Вызывается при запуске бота."""
    logger.info("Бот запущен в режиме polling...")
    logger.info(f"Бот с ID {bot.id} готов к работе")


async def on_shutdown(dispatcher: Dispatcher, bot: Bot) -> None:
    """Вызывается при остановке бота."""
    logger.info("Бот остановлен.")


async def main() -> None:
    """Точка входа в приложение."""
    # Загрузка переменных окружения из .env файла
    load_dotenv()

    # Получение токена бота из переменных окружения
    bot_token = os.environ.get("TELEGRAM_BOT_TOKEN")
    if not bot_token:
        raise ValueError(
            "TELEGRAM_BOT_TOKEN не найден в переменных окружения. "
            "Создайте .env файл с токеном от @BotFather."
        )

    # Настройка логирования
    setup_logging()
    logger.info("Инициализация бота...")

    # Создание экземпляров Bot и Dispatcher
    bot_instance = Bot(token=bot_token)
    dispatcher_instance = Dispatcher()

    # Сохраняем экземпляры в модульные переменные
    # для доступа из хендлеров
    global bot, dp
    bot = bot_instance
    dp = dispatcher_instance

    # Регистрация хендлеров
    # business_message — событие для бизнес-сообщений (Telegram Business API)
    
    # Debug-хендлер ПЕРЕД основным — ловит ВСЕ business_message без фильтров
    # dispatcher_instance.business_message.register(on_business_message_debug)
    
    # Основной хендлер — только голосовые сообщения
    dispatcher_instance.business_message.register(
        on_business_message,
        VoiceContentFilter(),
    )

    # Регистрация callback-функций жизненного цикла
    dispatcher_instance.startup.register(on_startup)
    dispatcher_instance.shutdown.register(on_shutdown)

    logger.info("Запуск polling с allowed_updates...")
    logger.info(
        f"allowed_updates: {[name for name in dir(Update) if not name.startswith('_')][:20]}..."
    )
    try:
        # Явно указываем, какие типы обновлений хотим получать.
        # Без этого Telegram может не шутить business_message события через polling.
        await dispatcher_instance.start_polling(
            bot_instance,
            allowed_updates=[
                "message",              # обычные сообщения
                "business_message",     # сообщения из бизнес-аккаунтов (основное)
                "edited_business_message",  # отредактированные бизнес-сообщения
            ],
        )
    finally:
        await bot_instance.session.close()
        await on_shutdown(dispatcher_instance, bot_instance)


if __name__ == "__main__":
    try:
        import asyncio
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Бот остановлен пользователем.")
    except Exception as exc:
        logger.error(f"Критическая ошибка: {exc}", exc_info=True)