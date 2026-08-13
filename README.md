# pay-relay

Асинхронный микросервис приёма и обработки платежей.

Стек: FastAPI, PostgreSQL, RabbitMQ (FastStream), SQLAlchemy 2.0, Alembic, Docker.

## Быстрый старт

```bash
cp .env.example .env
docker compose up -d
uv sync
uv run alembic upgrade head
uv run uvicorn app.main:app --reload
```

Отдельные процессы:

```bash
# публикация outbox -> RabbitMQ
uv run python -m app.outbox_publisher

# обработка платежей + webhook
uv run python -m app.consumer
```

## API

Ключ по умолчанию: `dev-api-key-change-me` (см. `.env`).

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
```

После обработки consumer шлёт webhook (до 3 попыток с экспоненциальной задержкой).  
Если webhook окончательно падает — сообщение уходит в `payments.dlq`.

RabbitMQ UI: http://127.0.0.1:15672 (guest/guest).

## Статус

Webhook + retry + DLQ готовы. Полный docker-compose сервисов api/consumer — дальше.
