import logging
import os
import subprocess
import tempfile



logger = logging.getLogger(__name__)

# Добавляем встроенный ffmpeg в PATH


class FfmpegProcessor:
    """Вспомогательный класс для конвертации аудиофайлов через встроенный ffmpeg.
    
    Использует библиотеку static_ffmpeg, которая включает встроенный бинарник ffmpeg.
    Работает с ЛЮБЫМ форматом: OGG, MP4, MOV, M4A и др.
    """

    @staticmethod
    def convert_to_wav(audio_path: str, output_dir: str = "/tmp") -> str:
        """Конвертировать аудиофайл в WAV формат (16 kHz, mono).

        Args:
            audio_path: Путь к входному аудиофайлу (OGG, MP4, MOV, M4A и др.).
            output_dir: Директория для временного WAV файла.

        Returns:
            Путь к созданному WAV файлу.
        """
        # Создаем временный WAV файл в указанной директории
        temp_wfd, temp_wav_path = tempfile.mkstemp(
            suffix=".wav",
            dir=output_dir,
            prefix="tg_transcriber_",
        )
        os.close(temp_wfd)

        logger.info(f"🔄 Конвертация {audio_path} -> {temp_wav_path}")

        result = subprocess.run(
            [
                "ffmpeg",  # Использует встроенный бинарник static_ffmpeg!
                "-i", audio_path,
                "-ar", "16000",  # 16 kHz
                "-ac", "1",      # моно
                "-y",            # перезаписать
                temp_wav_path,
            ],
            capture_output=True,
            check=True,
        )

        logger.info("✅ Конвертация завершена успешно")
        return temp_wav_path
