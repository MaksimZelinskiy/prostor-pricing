.PHONY: help install test lint format clean docker-build docker-up docker-down docker-logs

help: ## Показать справку
	@echo "Доступные команды:"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

install: ## Установить зависимости
	pip install -r requirements.txt

test: ## Запустить тесты
	pytest tests/ -v --cov=app --cov-report=html

test-unit: ## Запустить только unit тесты
	pytest tests/ -v -m "unit" --cov=app

test-integration: ## Запустить только integration тесты
	pytest tests/ -v -m "integration" --cov=app

lint: ## Проверить код линтерами
	flake8 app/ tests/
	mypy app/
	black --check app/ tests/

format: ## Отформатировать код
	black app/ tests/
	isort app/ tests/

clean: ## Очистить временные файлы
	find . -type f -name "*.pyc" -delete
	find . -type d -name "__pycache__" -delete
	find . -type d -name "*.egg-info" -exec rm -rf {} +
	rm -rf .pytest_cache/
	rm -rf htmlcov/
	rm -rf .coverage

docker-build: ## Собрать Docker образ
	docker-compose build --no-cache

docker-up: ## Запустить контейнеры
	docker-compose up -d

docker-down: ## Остановить контейнеры
	docker-compose down

docker-logs: ## Показать логи контейнеров
	docker-compose logs -f

docker-test: ## Запустить тесты в Docker
	docker-compose exec api pytest tests/ -v

migrate: ## Применить миграции
	docker-compose exec api alembic upgrade head

migrate-create: ## Создать новую миграцию
	docker-compose exec api alembic revision --autogenerate -m "$(message)"

seed: ## Заполнить базу тестовыми данными
	docker-compose exec api python -m seeds.demo_data

api-test: ## Протестировать API
	curl -X POST "http://localhost:8000/calculate-price" \
		-H "Content-Type: application/json" \
		-d '{"product_sku": "ABC-123", "store_code": "K01", "qty": 3}'

health-check: ## Проверить здоровье сервиса
	curl -X GET "http://localhost:8000/health"

metrics: ## Получить метрики
	curl -X GET "http://localhost:8000/metrics"

dev-setup: install format lint ## Настройка окружения разработки

ci: lint test ## Запустить CI pipeline
