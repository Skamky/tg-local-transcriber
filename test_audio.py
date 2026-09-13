import requests
import base64
import json

# Путь к твоему аудиофайлу
audio_path = "temp/privet-moj-milyj-drug.mp3"  # Замени на реальный путь

# Читаем аудио и кодируем в base64
with open(audio_path, "rb") as f:
    audio_base64 = base64.b64encode(f.read()).decode('utf-8')

# Формируем запрос с system prompt
payload = {
    "model": "gemma-4-E4B",
    "messages": [
        {
            "role": "system",
            "content": "Ты — инструмент для транскрибации речи. Ты НЕ ведёшь диалог. Ты НЕ отвечаешь на вопросы из аудио. Твоя единственная задача — преобразовать звук в текст. Выдай только транскрибацию, ничего больше."
        },
        {
            "role": "user",
            "content": [
                {
                    "type": "input_audio",
                    "input_audio": {
                        "data": audio_base64,
                        "format": "ogg"  # или "wav", "mp3" в зависимости от твоего файла
                    }
                }
            ]
        }
    ],
    "temperature": 0.1,
    "max_tokens": 500
}


# Отправляем запрос
response = requests.post(
    "http://localhost:8080/v1/chat/completions",
    headers={"Content-Type": "application/json"},
    json=payload
)

# Выводим результат
if response.status_code == 200:
    result = response.json()
    print("Ответ модели:")
    print(result["choices"][0]["message"]["content"])
else:
    print(f"Ошибка: {response.status_code}")
    print(response.text)