import os
import logging

from .base import BaseTranscriber
from .whisper import WhisperTranscriber
from .gemma import GemmaTranscriber

__all__ = ["BaseTranscriber", "WhisperTranscriber", "GemmaTranscriber", "get_transcriber"]


def get_transcriber() -> BaseTranscriber:
    """Фабрика для создания транскрибера на основе переменной окружения TRANSCRIBER_TYPE.

    Возвращает:
        Экземпляр BaseTranscriber (WhisperTranscriber или GemmaTranscriber).

    Raises:
        ValueError: Если TRANSCRIBER_TYPE не распознан.
    """
    transcriber_type = os.getenv("TRANSCRIBER_TYPE", "gemma").lower()

    if transcriber_type == "whisper":
        logger = logging.getLogger(__name__)
        logger.info("✅ Транскрайбер: Whisper запущен")
        return WhisperTranscriber.create_from_env()
    elif transcriber_type in ("gemma", "lm-studio", "lmstudio"):
        logger = logging.getLogger(__name__)
        logger.info("✅ Транскрайбер: Gemma запущен")
        transcriber = GemmaTranscriber.create_from_env()
        
        # Логируем статус подключения
        if transcriber.connection_ok:
            logger.info(f"📦 Доступно моделей: {len(transcriber.available_models)}")
        else:
            logger.warning(
                "⚠️ Не удалось подключиться к LM Studio. "
                "Убедитесь что сервер запущен."
            )
        
        return transcriber
    else:
        raise ValueError(
            f"Неизвестный TRANSCRIBER_TYPE: '{transcriber_type}'. "
            "Ожидаются: 'whisper', 'gemma' или 'lm-studio'."
        )
