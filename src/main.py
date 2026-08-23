import os
import asyncio
import logging
from pathlib import Path
from aiogram import Bot, Dispatcher, F
from aiogram.types import Message
from dotenv import load_dotenv
from faster_whisper import WhisperModel

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

# Глобальная очередь задач и модель
transcription_queue = asyncio.Queue()
whisper_model = None


async def worker(worker_id: int):
    """Фоновый воркер, который бесконечно забирает задачи из очереди."""
    global whisper_model
    logger.info(f"👷 Воркер #{worker_id} запущен и ожидает задачи...")

    while True:
        # Ждем задачу из очереди
        message, temp_message_id, business_connection_id = await transcription_queue.get()
        temp_file_path = f"/tmp/voice_{message.message_id}.ogg"

        try:
            logger.info(f"🔄 Воркер #{worker_id} начал обработку задачи для чата {message.chat.id}")

            # 1. Скачивание аудио
            file = await message.bot.get_file(message.voice.file_id)
            await message.bot.download(file, destination=temp_file_path)

            # 2. Расшифровка (блокирует поток, но это ОК, так как мы в отдельной корутине)
            # В функции worker() замените вызов transcribe на:
            segments, info = whisper_model.transcribe(
	            temp_file_path,
	            beam_size=10,  # Увеличиваем точность поиска
	            language="ru",
	            vad_filter=True,  # Отсекаем тишину и шумы
	            vad_parameters=dict(
		            min_silence_duration_ms=500,  # Пауза > 0.5с = конец фразы
		            speech_pad_ms=200,  # Буфер вокруг речи
	            ),
            )
            text = " ".join([segment.text for segment in segments]).strip()



            # 3. Редактирование сообщения с результатом
            final_text = f"🤖: {text}" if text else "🤖: 😔 Не удалось распознать речь."
            await message.bot.edit_message_text(
                chat_id=message.chat.id,
                message_id=temp_message_id,
                text=final_text,
                business_connection_id=business_connection_id,
            )
            logger.info(f"✅ Воркер #{worker_id} успешно завершил задачу.")

        except Exception as e:
            logger.error(f"❌ Ошибка в воркере #{worker_id}: {e}", exc_info=True)
            try:
                await message.bot.edit_message_text(
                    chat_id=message.chat.id,
                    message_id=temp_message_id,
                    text="🤖: 😔 Ошибка при расшифровке.",
                    business_connection_id=business_connection_id,
                )
            except Exception:
                pass
        finally:
            # Очистка временного файла
            if os.path.exists(temp_file_path):
                os.remove(temp_file_path)

            # Сообщаем очереди, что задача завершена
            transcription_queue.task_done()


async def handle_voice_message(message: Message) -> None:
    """Хендлер только кладет задачу в очередь и мгновенно отвечает."""
    business_connection_id = message.business_connection_id

    if not business_connection_id:
        logger.warning("business_connection_id отсутствует. Игнорируем.")
        return

    logger.info(f"🎤 Получено голосовое от {message.from_user.id} (chat: {message.chat.id})")

    # 1. Мгновенно отправляем заглушку
    try:
        temp_message = await message.bot.send_message(
            chat_id=message.chat.id,
            text="🤖: ⏳ Добавлено в очередь на расшифровку...",
            business_connection_id=business_connection_id,
            reply_to_message_id=message.message_id,
        )
    except Exception as e:
        logger.error(f"Не удалось отправить заглушку: {e}")
        return

    # 2. Кладем задачу в очередь. Хендлер завершается мгновенно!
    await transcription_queue.put((message, temp_message.message_id, business_connection_id))
    logger.info(f"📥 Задача добавлена в очередь. Размер очереди: {transcription_queue.qsize()}")


async def on_startup(dispatcher: Dispatcher, bot: Bot):
    """Загрузка модели и запуск воркеров при старте."""
    global whisper_model
    model_size = os.getenv("WHISPER_MODEL_SIZE", "base")
    models_dir = os.getenv("WHISPER_MODELS_PATH", "/app/models")

    # Создаем директорию для моделей
    Path(models_dir).mkdir(parents=True, exist_ok=True)

    logger.info(f"🔄 Загрузка faster-whisper модели '{model_size}' в {models_dir}...")
    # compute_type="int8" критически важен для экономии RAM на CPU
    whisper_model = WhisperModel(
        model_size,
        download_root=models_dir,
        device="cpu",
        compute_type="int8"
    )
    logger.info("✅ Модель загружена!")

    # Запускаем 2 фоновых воркера (параллельная обработка 2 голосовых)
    num_workers = 2
    for i in range(num_workers):
        asyncio.create_task(worker(i), name=f"whisper_worker_{i}")
    logger.info(f"🚀 Запущено {num_workers} фоновых воркеров.")


async def main():
    """Точка входа в приложение."""
    load_dotenv()

    bot_token = os.getenv("TELEGRAM_BOT_TOKEN")
    if not bot_token:
        raise ValueError("TELEGRAM_BOT_TOKEN не найден в .env")

    logger.info("🚀 Инициализация бота...")

    bot = Bot(token=bot_token)
    dp = Dispatcher()

    # Регистрируем хендлер ТОЛЬКО для бизнес-сообщений с голосом
    dp.business_message.register(handle_voice_message, F.voice)

    # Регистрируем startup-событие
    dp.startup.register(on_startup)

    logger.info("📡 Запуск polling...")
    try:
        await dp.start_polling(bot)
    finally:
        await bot.session.close()
        logger.info("🛑 Бот остановлен.")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("🛑 Бот остановлен пользователем (Ctrl+C).")
    except Exception as exc:
        logger.error(f"💥 Критическая ошибка: {exc}", exc_info=True)