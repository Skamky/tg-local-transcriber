import base64
import logging
logging.getLogger("httpx").setLevel(logging.DEBUG)
logging.getLogger("httpx").addHandler(logging.StreamHandler())

import os
from pathlib import Path
from typing import TYPE_CHECKING

from openai import OpenAI
from openai.types.chat.chat_completion_user_message_param import ChatCompletionUserMessageParam
from openai.types.chat.chat_completion_content_part_text_param import ChatCompletionContentPartTextParam
from openai.types.chat.chat_completion_content_part_input_audio_param import (
    ChatCompletionContentPartInputAudioParam,
    InputAudio,
)

from .base import BaseTranscriber
from ..ffmpeg_processor import FfmpegProcessor

if TYPE_CHECKING:
    from .gemma import GemmaTranscriber

logger = logging.getLogger(__name__)




class GemmaTranscriber(BaseTranscriber):
    """Транскрайбер на основе LM Studio и модели Gemma."""

    def __init__(
        self,
        lm_studio_url: str = "http://localhost:1234/v1",
        api_key: str = "lm-studio",
        model: str = "google/gemma-4-12b-qat",
        temperature: float = 0.3,
        max_tokens: int = 512,
        transcription_prompt: str = "Расшифруй эту запись и кратко перескажи суть.",
    ):
        """Инициализировать транскрибер.

        Args:
            lm_studio_url: URL LM Studio API.
            api_key: API ключ для LM Studio.
            model: Имя модели.
            temperature: Температура генерации.
            max_tokens: Макс. количество токенов.
            transcription_prompt: Текстовый запрос для транскрипции.
        """
        self._lm_studio_url = lm_studio_url
        self._client = OpenAI(
            base_url=lm_studio_url,
            api_key=api_key,
        )
        self._model = model
        self._temperature = temperature
        self._max_tokens = max_tokens
        self._transcription_prompt = transcription_prompt
        self._ffmpeg_processor = FfmpegProcessor()
        self._available_models: list[str] = []
        self._connection_ok = False

    @classmethod
    def create_from_env(cls) -> "GemmaTranscriber":
        """Создает GemmaTranscriber на основе переменных окружения.
        
        При создании проверяется подключение к LM Studio API
        и загружается список доступных моделей.
        """
        lm_studio_url = os.getenv("LM_STUDIO_URL", "http://localhost:1234/v1")
        api_key = os.getenv("LM_STUDIO_API_KEY", "lm-studio")
        model = os.getenv("GEMMA_MODEL", "google/gemma-4-12b-qat")
        temperature = float(os.getenv("GEMMA_TEMPERATURE", "0.3"))
        max_tokens = int(os.getenv("GEMMA_MAX_TOKENS", "512"))
        transcription_prompt = os.getenv(
            "GEMMA_TRANSCRIPTION_PROMPT",
            "Расшифруй эту запись и кратко перескажи суть.",
        )
        instance = cls(
            lm_studio_url=lm_studio_url,
            api_key=api_key,
            model=model,
            temperature=temperature,
            max_tokens=max_tokens,
            transcription_prompt=transcription_prompt,
        )
        instance._validate_connection()
        return instance

    def _validate_connection(self) -> None:
        """Проверяет подключение к LM Studio API и загружает список моделей.
        
        Этот метод вызывается при создании инстанса через create_from_env
        для раннего обнаружения проблем с подключением.
        """
        try:
            models = self._client.models.list()
            self._available_models = [m.id for m in models.data]
            self._connection_ok = True
            
            logger.info(f"✅ Подключение к {self._lm_studio_url} успешно")
            logger.info(f"📦 Доступные модели ({len(self._available_models)}): {self._available_models}")
            
            # Проверяем, что нужная модель доступна
            if self._model not in self._available_models:
                logger.warning(
                    f"⚠️ Модель '{self._model}' не найдена в списке доступных. "
                    f"Возможно, её нужно загрузить в LM Studio."
                )
            else:
                logger.info(f"✅ Модель '{self._model}' доступна")
                
        except Exception as e:
            self._connection_ok = False
            self._available_models = []
            logger.error(
                f"❌ Ошибка подключения к '{self._lm_studio_url}': {e}. "
                f"Убедитесь, что LM Studio запущен и сервер активен."
            )
    
    @property
    def available_models(self) -> list[str]:
        """Возвращает список доступных моделей."""
        return self._available_models
    
    @property
    def connection_ok(self) -> bool:
        """Возвращает True если подключение успешно."""
        return self._connection_ok
    
    def transcribe_audio(self, audio_path: str) -> str:
        # TODO: Заменить Whisper на нативную аудио-транскрипцию через Gemma 4 12B
        # Блокер: llama.cpp server не поддерживает input_audio (issue #21868)
        # Ссылка: https://github.com/ggml-org/llama.cpp/issues/21868
        # планируется:
        # Потом: Direct audio → Gemma (end-to-end)


        """Расшифровать аудиофайл и вернуть текст.

        Args:
            audio_path: Путь к аудиофайлу в формате (.ogg, .wav и др.).

        Returns:
            Расшифрованный текст.
        """
        # Конвертируем в WAV если нужно
        wav_path = self._ffmpeg_processor.convert_to_wav(audio_path)

        try:
            # Читаем WAV и кодируем в base64
            with open(wav_path, "rb") as f:
                audio_b64 = base64.b64encode(f.read()).decode()

            # Отправляем запрос в LM Studio
            audio_input = InputAudio(
                data=audio_b64,
                format="wav",
            )
            audio_part = ChatCompletionContentPartInputAudioParam(
                type="input_audio",
                input_audio=audio_input,
            )
            text_part = ChatCompletionContentPartTextParam(
                type="text",
                text=self._transcription_prompt,
            )
            user_message = ChatCompletionUserMessageParam(
                role="user",
                content=[audio_part, text_part],
            )

            response = self._client.chat.completions.create(
                model=self._model,
                messages=[user_message],
                temperature=self._temperature,
                max_tokens=self._max_tokens,
            )

            return response.choices[0].message.content

        finally:
            # Очищаем временный файл
            Path(wav_path).unlink(missing_ok=True)