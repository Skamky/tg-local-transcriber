import logging
import os
from pathlib import Path
from typing import TYPE_CHECKING

from faster_whisper import WhisperModel

from .base import BaseTranscriber

if TYPE_CHECKING:
    from .whisper import WhisperTranscriber

logger = logging.getLogger(__name__)


class WhisperTranscriber(BaseTranscriber):
    """Транскрайбер на основе faster-whisper."""

    def __init__(self, model_size: str = "base", models_dir: str = "/app/models"):
        self._model: WhisperModel | None = None
        self._model_size = model_size
        self._models_dir = models_dir
        self._load_model()

    @classmethod
    def create_from_env(cls) -> "WhisperTranscriber":
        """Создает WhisperTranscriber на основе переменных окружения."""
        model_size = os.getenv("WHISPER_MODEL_SIZE", "base")
        models_dir = os.getenv("WHISPER_MODELS_PATH", "/app/models")
        return cls(model_size=model_size, models_dir=models_dir)

    def _load_model(self) -> None:
        """Загружает модель Whisper."""
        Path(self._models_dir).mkdir(parents=True, exist_ok=True)

        logger.info(f"🔄 Загрузка модели Whisper '{self._model_size}' в {self._models_dir}...")
        self._model = WhisperModel(
            self._model_size,
            download_root=self._models_dir,
            device="cpu",
            compute_type="int8",
        )
        logger.info("✅ Модель Whisper успешно загружена и готова к работе!")

    def transcribe_audio(self, audio_path: str) -> str:
        """Расшифровать аудиофайл и вернуть текст.

        Args:
            audio_path: Путь к аудиофайлу.

        Returns:
            Расшифрованный текст.
        """
        if self._model is None:
            raise RuntimeError("Модель Whisper не загружена.")

        segments, _ = self._model.transcribe(
            audio_path,
            beam_size=10,
            language="ru",
            vad_filter=True,
            vad_parameters=dict(
                min_silence_duration_ms=500,
                speech_pad_ms=200,
            ),
        )

        text = " ".join(segment.text.strip() for segment in segments).strip()
        return text
