# syntax=docker/dockerfile:1
FROM python:3.14-slim

# Устанавливаем системные зависимости
# ffmpeg для работы с аудио, build-essential для компиляции Python пакетов,
# libavcodec-dev/libavformat-dev/libswresample-dev для FFmpeg bindings
RUN apt-get update && apt-get install -y \
    ffmpeg \
    build-essential \
    git \
    libavcodec-dev \
    libavformat-dev \
    libswresample-dev \
    && rm -rf /var/lib/apt/lists/*

# Устанавливаем рабочую директорию
WORKDIR /app

# Оптимизация кэша: сначала устанавливаем Python зависимости,
# чтобы при изменении кода слои кэша не инвалидировались
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Копируем код приложения
COPY src/ ./src/

# Создаём папку для моделей Whisper
RUN mkdir -p /app/models

# Переменные окружения по умолчанию
ENV PYTHONUNBUFFERED=1
ENV WHISPER_MODELS_PATH=/app/models

# Команда запуска
CMD ["python", "-m", "pychat"]