# pay-relay

Асинхронный микросервис приёма и обработки платежей.

Стек: FastAPI, PostgreSQL, RabbitMQ (FastStream), SQLAlchemy 2.0, Alembic, Docker.

## Быстрый старт

```bash
cp .env.example .env
docker compose up -d --build
```

Поднимаются postgres, rabbitmq, api, publisher и consumer. Миграции накатываются при старте api.

## API

Ключ по умолчанию: `dev-api-key-change-me` (см. `.env` / `API_KEY`).

```bash
curl http://127.0.0.1:8000/health

curl -s -X POST http://127.0.0.1:8000/api/v1/payments \
  -H "Content-Type: application/json" \
  -H "X-API-Key: dev-api-key-change-me" \
  -H "Idempotency-Key: order-1001" \
  -d '{
    "amount": "150.00",
    "currency": "RUB",
    "description": "Test payment",
    "metadata": {"order_id": "1001"},
    "webhook_url": "https://example.com/hooks/payments"
  }'

curl -s http://127.0.0.1:8000/api/v1/payments/<payment_id> \
  -H "X-API-Key: dev-api-key-change-me"
```

Consumer эмулирует шлюз (2–5 сек, ~90% success) и шлёт webhook (до 3 попыток).  
Если webhook окончательно падает — сообщение уходит в `payments.dlq`.

RabbitMQ UI: http://127.0.0.1:15672 (guest/guest).

Локальный запуск без Docker:

```bash
uv sync
uv run alembic upgrade head
uv run uvicorn app.main:app --reload
uv run python -m app.outbox_publisher
uv run python -m app.consumer
```
