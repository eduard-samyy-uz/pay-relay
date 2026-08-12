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

# обработка платежей
uv run python -m app.consumer
```

## API

Ключ по умолчанию: `dev-api-key-change-me` (см. `.env`).

```bash
# health
curl http://127.0.0.1:8000/health

# создать платёж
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

# получить платёж
curl -s http://127.0.0.1:8000/api/v1/payments/<payment_id> \
  -H "X-API-Key: dev-api-key-change-me"
```

RabbitMQ UI: http://127.0.0.1:15672 (guest/guest).

## Статус

Consumer обрабатывает `payments.new` (эмуляция шлюза 2–5 сек, ~90% success). Webhook / DLQ — дальше.
