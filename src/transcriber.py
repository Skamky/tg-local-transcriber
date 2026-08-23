import os
import time
import logging
from pathlib import Path
from faster_whisper import WhisperModel

logger = logging.getLogger(__name__)

# Приватная переменная для хранения экземпляра модели
_model = None


def init_transcriber():
	"""Инициализирует и загружает модель Whisper в память."""
	global _model
	model_size = os.getenv("WHISPER_MODEL_SIZE", "base")
	models_dir = os.getenv("WHISPER_MODELS_PATH", "/app/models")

	Path(models_dir).mkdir(parents=True, exist_ok=True)

	logger.info(f"🔄 Загрузка модели Whisper '{model_size}' в {models_dir}...")
	_model = WhisperModel(
		model_size,
		download_root=models_dir,
		device="cpu",
		compute_type="int8"  # Критически важно для экономии RAM
	)
	logger.info("✅ Модель Whisper успешно загружена и готова к работе!")


def transcribe_audio(file_path: str) -> tuple[str, float, str, float]:
	"""
	Расшифровывает аудиофайл.

	Args:
		file_path: Путь к аудиофайлу (.ogg)

	Returns:
		Кортеж: (расшифрованный_текст, время_затраченное_на_расшифровку_в_сек, язык, вероятность_языка)
	"""
	if _model is None:
		raise RuntimeError("Модель Whisper не инициализирована. Вызовите init_transcriber() при старте.")

	start_time = time.time()

	segments, info = _model.transcribe(
		file_path,
		beam_size=10,
		language="ru",
		vad_filter=True,
		vad_parameters=dict(
			min_silence_duration_ms=500,
			speech_pad_ms=200,
		),
	)

	# Собираем текст из сегментов
	text = " ".join([segment.text.strip() for segment in segments]).strip()
	duration = time.time() - start_time

	return text, duration, info.language, info.language_probability