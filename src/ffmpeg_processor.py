import logging
import os
import subprocess
import tempfile


logger = logging.getLogger(__name__)



class FfmpegProcessor:
    """Вспомогательный класс для конвертации аудиофайлов через ffmpeg."""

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
                "ffmpeg",
                "-i", audio_path,
                "-ar", "16000",
                "-ac", "1",
                "-y",
                temp_wav_path,
            ],
            capture_output=True,
            check=True,
        )

        logger.info("✅ Конвертация завершена успешно")
        return temp_wav_path