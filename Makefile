.PHONY: help install test lint format clean up down build logs migrate seed

PYTHON := python
PIP := pip

help: ## Показать справку
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | \
	awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-18s\033[0m %s\n", $$1, $$2}'

install: ## Установить зависимости
	$(PIP) install -r requirements.txt

test: ## Запустить тесты локально
	PYTHONPATH=. pytest -v --no-cov --maxfail=1 --disable-warnings

test-cov: ## Запустить тесты с покрытием
	PYTHONPATH=. pytest -v --cov=app --cov-report=term-missing

lint: ## Проверить код линтерами
	flake8 app/ tests/
	mypy app/
	black --check app/ tests/
	isort --check app/ tests/

format: ## Отформатировать код
	black app/ tests/
	isort app/ tests/

clean: ## Очистить временные файлы
	find . -type f -name "*.pyc" -delete
	find . -type d -name "__pycache__" -exec rm -rf {} +
	rm -rf .pytest_cache .coverage htmlcov

# Docker
build: ## Собрать образы
	docker-compose build --no-cache

up: ## Запустить контейнеры
	docker-compose up -d

down: ## Остановить контейнеры
	docker-compose down

logs: ## Показать логи контейнеров
	docker-compose logs -f

docker-test: ## Запустить тесты внутри контейнера
	docker-compose exec api pytest -v

migrate: ## Применить миграции
	docker-compose exec api alembic upgrade head

seed: ## Заполнить БД демо-данными
	docker-compose exec api python -m seeds.demo_data
