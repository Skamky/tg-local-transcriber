from abc import ABC, abstractmethod


class BaseTranscriber(ABC):
    """Базовый абстрактный класс для транскрайеров."""

    @abstractmethod
    def transcribe_audio(self, audio_path: str) -> str:
        """Расшифровать аудиофайл и вернуть текст.

        Args:
            audio_path: Путь к аудиофайлу в формате (.ogg).

        Returns:
            Расшифрованный текст.
        """
        pass