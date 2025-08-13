# prostor-pricing

Сервис расчета цен с поддержкой акций и скидок.

## Архитектура

Сервис построен на FastAPI с использованием PostgreSQL для хранения данных и Redis для кэширования. Архитектура следует принципам ООП и SOLID:

### Основные компоненты:

- **API Layer**: FastAPI роутеры для обработки HTTP запросов
- **Services Layer**: ООП сервисы для бизнес-логики
  - `PriceCalculator`: Основной класс для расчета цен (Facade Pattern)
  - `ProductService`: Работа с товарами (Single Responsibility)
  - `StoreService`: Работа с магазинами (Single Responsibility)
  - `PromotionManager`: Управление акциями (Single Responsibility)
  - `CacheManager`: Управление кэшем (Single Responsibility)
  - `DiscountCalculator`: Расчет скидок (Single Responsibility)
  - `PromotionSelector`: Логика селекторов акций (Single Responsibility)
- **Data Layer**: SQLAlchemy ORM с Alembic для миграций
- **Cache Layer**: Redis для кэширования результатов расчета
- **Validation**: Pydantic схемы для валидации входных/выходных данных
- **Middleware**: Логирование, обработка ошибок, rate limiting
- **Monitoring**: Health checks, метрики, логирование

### Принципы ООП:

- **Single Responsibility Principle**: Каждый класс отвечает за одну задачу
- **Open/Closed Principle**: Код открыт для расширения, закрыт для модификации
- **Dependency Inversion**: Зависимости инжектируются через конструкторы
- **Encapsulation**: Внутренняя логика скрыта в классах
- **Inheritance**: Использование наследования где это уместно

Архитектура следует принципам чистой архитектуры с разделением на слои и использованием dependency injection.

## Описание

API для расчета цен товаров с учетом:
- Базовой цены товара
- Количества товара
- Применяемых акций и скидок
- Приоритетов акций
- Кэширования результатов
- Мониторинга и логирования

## Логика расчета

1. **Базовая цена**: Цена за единицу товара из базы данных
2. **Общая сумма**: `base_price * qty` - сумма заказа до применения скидок
3. **Скидки**: Применяются согласно правилам акций
4. **Итоговая цена**: `общая_сумма - сумма_скидок`

**Пример:**
- Товар: 100.00 за единицу
- Количество: 3
- Общая сумма: 100.00 × 3 = 300.00
- Скидка 10%: 300.00 × 0.1 = 30.00
- Итоговая цена: 300.00 - 30.00 = 270.00

## API Endpoints

### POST /calculate-price

Рассчитывает цену товара с учетом акций.

**Request:**
```json
{
  "product_sku": "ABC-123",
  "store_code": "K01", 
  "qty": 3
}
```

**Response:**
```json
{
  "product_sku": "ABC-123",
  "store_code": "K01",
  "qty": 3,
  "base_price": 100.00,        // Цена за единицу товара
  "discounts": [
    {
      "promotion_id": 1,
      "rule_type": "percent",
      "amount": 30.0           // Сумма скидки
    }
  ],
  "final_price": 270.0,        // Итоговая цена
  "applied_promotion_ids": [1],
  "calculated_at": "2025-08-13T21:55:09.372497"
}
```

### POST /refresh-cache

Очищает кэш для конкретного товара и магазина.

**Query Parameters:**
- `sku`: SKU товара
- `store`: код магазина  
- `qty`: количество

### GET /health

Проверка здоровья сервиса.

**Response:**
```json
{
  "status": "healthy",
  "timestamp": 1691961600.0,
  "version": "1.0.0",
  "app_name": "prostor-pricing",
  "redis": "connected",
  "database": "connected"
}
```

### GET /metrics

Метрики сервиса.

**Response:**
```json
{
  "timestamp": 1691961600.0,
  "redis": {
    "connected_clients": 1,
    "used_memory_human": "1.2M",
    "total_commands_processed": 150
  },
  "cache": {
    "total_keys": 5
  }
}
```

### GET /

Информация о сервисе.

## Примеры запросов

### curl
```bash
# Расчет цены
curl -X POST "http://localhost:8000/calculate-price" \
  -H "Content-Type: application/json" \
  -d '{
    "product_sku": "ABC-123",
    "store_code": "K01",
    "qty": 3
  }'

# Очистка кэша
curl -X POST "http://localhost:8000/refresh-cache?sku=ABC-123&store=K01&qty=3"

# Проверка здоровья
curl -X GET "http://localhost:8000/health"

# Метрики
curl -X GET "http://localhost:8000/metrics"
```

### httpie
```bash
# Расчет цены
http POST localhost:8000/calculate-price \
  product_sku="ABC-123" \
  store_code="K01" \
  qty=3

# Очистка кэша
http POST "localhost:8000/refresh-cache?sku=ABC-123&store=K01&qty=3"

# Проверка здоровья
http GET localhost:8000/health

# Метрики
http GET localhost:8000/metrics
```

## Типы скидок

- **percent**: Процентная скидка от общей суммы
- **fixed**: Фиксированная скидка на единицу товара
- **bundle**: Скидка при покупке определенного количества

## Возможности

### ✅ Реализовано:
- ООП архитектура с принципами SOLID
- Полное покрытие тестами (32 теста)
- Логирование всех операций
- Middleware для обработки ошибок
- Health check endpoints
- Метрики и мониторинг
- Rate limiting
- Валидация входных данных
- Кэширование с Redis
- Документация API (Swagger/ReDoc)
- Конфигурация для разных окружений
- Инструменты разработки (linting, formatting)
- Makefile для автоматизации

### 🔧 Инструменты разработки:
- **Black**: Форматирование кода
- **Flake8**: Линтинг
- **MyPy**: Статическая типизация
- **Pytest**: Тестирование с покрытием
- **Make**: Автоматизация задач

## Запуск

### Docker (рекомендуется)
```bash
# Сборка и запуск
make docker-build
make docker-up

# Проверка здоровья
make health-check

# Тестирование API
make api-test

# Остановка
make docker-down
```

### Локальная разработка
```bash
# Установка зависимостей
make install

# Настройка окружения
make dev-setup

# Запуск тестов
make test
```

## Разработка

### Структура проекта
```
prostor-pricing/
├── app/
│   ├── __init__.py
│   ├── main.py              # Точка входа приложения
│   ├── config.py            # Конфигурация
│   ├── logger.py            # Настройка логирования
│   ├── middleware.py        # Middleware
│   ├── exceptions.py        # Кастомные исключения
│   ├── constants.py         # Константы
│   ├── utils.py             # Утилиты
│   ├── cache.py             # Работа с Redis
│   ├── routers.py           # API endpoints
│   ├── schemas.py           # Pydantic схемы
│   ├── database/
│   │   ├── models.py        # SQLAlchemy модели
│   │   └── setup.py         # Настройка БД
│   ├── services/
│   │   └── pricing_service.py  # ООП сервисы
│   └── clients/
│       └── pricing.py       # Клиент для расчета цен
├── tests/                   # Тесты
├── migrations/              # Миграции Alembic
├── seeds/                   # Тестовые данные
├── requirements.txt         # Зависимости
├── pyproject.toml          # Конфигурация инструментов
├── Makefile                # Автоматизация задач
├── docker-compose.yml      # Docker Compose
├── Dockerfile              # Docker образ
└── README.md               # Документация
```

### Команды разработки
```bash
# Показать справку
make help

# Настройка окружения
make dev-setup

# Запуск тестов
make test
make test-unit
make test-integration

# Проверка качества кода
make lint
make format

# Работа с Docker
make docker-build
make docker-up
make docker-down
make docker-logs

# Работа с базой данных
make migrate
make seed

# API тестирование
make api-test
make health-check
make metrics
```

## Мониторинг

### Логирование
- Все запросы логируются с временем выполнения
- Ошибки логируются с полным стектрейсом
- Структурированные логи в JSON формате

### Метрики
- Статистика Redis
- Количество ключей в кэше
- Время выполнения запросов

### Health Checks
- Проверка подключения к Redis
- Проверка подключения к PostgreSQL
- Статус сервиса

## Безопасность

- Валидация всех входных данных
- Rate limiting для защиты от DDoS
- CORS настройки
- Обработка ошибок без утечки информации

## Производительность

- Кэширование результатов расчета
- Connection pooling для БД
- Асинхронная обработка запросов
- Оптимизированные SQL запросы

Сервис будет доступен на `http://localhost:8000`
Документация API: `http://localhost:8000/docs`