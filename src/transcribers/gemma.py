import base64
import logging
from pathlib import Path

from openai import OpenAI

from .base import BaseTranscriber
from ..ffmpeg_processor import FfmpegProcessor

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
        self._client = OpenAI(
            base_url=lm_studio_url,
            api_key=api_key,
        )
        self._model = model
        self._temperature = temperature
        self._max_tokens = max_tokens
        self._transcription_prompt = transcription_prompt
        self._ffmpeg_processor = FfmpegProcessor()

    def transcribe_audio(self, audio_path: str) -> str:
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
            response = self._client.chat.completions.create(
                model=self._model,
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "audio_url",
                                "audio_url": {
                                    "url": f"data:audio/wav;base64,{audio_b64}"
                                },
                            },
                            {
                                "type": "text",
                                "text": self._transcription_prompt,
                            },
                        ],
                    }
                ],
                temperature=self._temperature,
                max_tokens=self._max_tokens,
            )

            return response.choices[0].message.content

        finally:
            # Очищаем временный файл
            Path(wav_path).unlink(missing_ok=True)