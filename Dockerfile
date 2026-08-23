FROM python:3.14-slim

# Устанавливаем ffmpeg для работы с аудио (без доп инструментов)
RUN apt-get update && \
    apt-get install -y --no-install-recommends ffmpeg && \
    rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Копируем зависимости и устанавливаем их
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Копируем исходный код
COPY src/ ./src/

# Создаем директорию для моделей (будет проброшена как volume)
RUN mkdir -p /app/models

# Переменные окружения
ENV PYTHONUNBUFFERED=1
ENV WHISPER_MODELS_PATH=/app/models
ENV WHISPER_MODEL_SIZE=base

# Запуск бота
CMD ["python", "-m", "src"]