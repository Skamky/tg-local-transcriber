# Имя контейнера и образа
CONTAINER_NAME = tg-local-transcriber
IMAGE_NAME = tg-local-transcriber

# Путь к volume для кэша моделей (создается автоматически)
MODELS_VOLUME = $(shell pwd)/whisper_models

.PHONY: build run stop restart logs clean shell

# Сборка образа
build:
	@echo "🔨 Сборка Docker образа..."
	docker build -t $(IMAGE_NAME) .

# Запуск контейнера (с volume для моделей)
# Флаг --add-host добавляет host.docker.internal для доступа к сервисам на хост-машине
# Это позволяет контейнеру подключаться к LM Studio, работающему на хост-машине
run:
	@echo "🚀 Запуск контейнера..."
	docker run -d \
		--name $(CONTAINER_NAME) \
		--add-host host.docker.internal:host-gateway \
		--env-file .env \
		-v $(MODELS_VOLUME):/app/models \
		--restart unless-stopped \
		$(IMAGE_NAME)

# Остановка контейнера
stop:
	@echo "🛑 Остановка контейнера..."
	docker stop $(CONTAINER_NAME) || true
	docker rm $(CONTAINER_NAME) || true

# Перезапуск (stop + run)
restart: stop run

# Просмотр логов в реальном времени
logs:
	docker logs -f $(CONTAINER_NAME)

# Полная очистка (контейнер + образ + volume с моделями)
clean:
	@echo "🧹 Полная очистка..."
	docker stop $(CONTAINER_NAME) || true
	docker rm $(CONTAINER_NAME) || true
	docker rmi $(IMAGE_NAME) || true
	@read -p "Удалить volume с моделями Whisper? (y/N): " confirm; \
	if [ "$$confirm" = "y" ]; then \
		rm -rf $(MODELS_VOLUME); \
		echo "✅ Volume удален"; \
	else \
		echo "⏭️  Volume сохранен"; \
	fi

# Войти в shell контейнера (для отладки)
shell:
	docker exec -it $(CONTAINER_NAME) /bin/bash

# Быстрый rebuild и restart (после изменения кода)
rebuild: stop build run

# Показать статус контейнера
status:
	@docker ps -a --filter "name=$(CONTAINER_NAME)" --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"