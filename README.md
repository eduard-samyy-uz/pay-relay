# pay-relay

Асинхронный микросервис приёма и обработки платежей.

Стек: FastAPI, PostgreSQL, RabbitMQ (FastStream), SQLAlchemy 2.0, Alembic, Docker.

## Как устроено

```
Client -> API -> Postgres (payment + outbox)
                    |
              outbox_publisher -> RabbitMQ (payments.new)
                    |
                 consumer -> эмуляция шлюза -> webhook клиенту
```

- **API** принимает платёж, пишет `payments` и outbox-запись в одной транзакции, отвечает `202`.
- **Publisher** читает pending outbox, публикует в очередь, помечает `published`.
- **Consumer** берёт сообщение, 2–5 сек «шлюз» (≈90% success), обновляет статус, шлёт webhook.
- Повтор `POST` с тем же `Idempotency-Key` возвращает уже созданный платёж.
- Webhook — до 3 попыток с экспоненциальной паузой; после исчерпания сообщение уходит в `payments.dlq`.

## Быстрый старт

```bash
cp .env.example .env
docker compose up -d --build
```

Поднимаются `postgres`, `rabbitmq`, `api`, `publisher`, `consumer`. Миграции накатываются при старте `api`.

Проверка:

```bash
curl http://127.0.0.1:8000/health
```

Если порт 8000 занят, задай `API_PORT` в `.env` (например `8080`).

## Переменные окружения

| Переменная | По умолчанию | Назначение |
|---|---|---|
| `APP_NAME` | `pay-relay` | имя сервиса |
| `DEBUG` | `false` | SQLAlchemy echo |
| `API_KEY` | `dev-api-key-change-me` | ключ для `X-API-Key` |
| `API_PORT` | `8000` | внешний порт API в compose |
| `DATABASE_URL` | `postgresql+asyncpg://pay:pay@localhost:5432/pay_relay` | Postgres |
| `RABBITMQ_URL` | `amqp://guest:guest@localhost:5672/` | RabbitMQ |
| `PAYMENTS_QUEUE` | `payments.new` | очередь новых платежей |
| `PAYMENTS_DLQ` | `payments.dlq` | dead letter queue |
| `OUTBOX_POLL_INTERVAL` | `1.0` | пауза publisher, сек |
| `WEBHOOK_MAX_ATTEMPTS` | `3` | попыток webhook |
| `WEBHOOK_BACKOFF_BASE` | `1.0` | база backoff, сек |

## API

Ключ: значение `API_KEY` из `.env`.

### Создать платёж

```bash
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

Ответ `202`:

```json
{"payment_id":"...","status":"pending","created_at":"..."}
```

### Получить платёж

```bash
curl -s http://127.0.0.1:8000/api/v1/payments/<payment_id> \
  -H "X-API-Key: dev-api-key-change-me"
```

Через несколько секунд `status` станет `succeeded` или `failed`, появится `processed_at`.

### E2E сценарий

```bash
# 1. health
curl http://127.0.0.1:8000/health

# 2. создать платёж, сохранить payment_id из ответа
curl -s -X POST http://127.0.0.1:8000/api/v1/payments \
  -H "Content-Type: application/json" \
  -H "X-API-Key: dev-api-key-change-me" \
  -H "Idempotency-Key: e2e-demo-1" \
  -d '{"amount":"10.00","currency":"RUB","description":"e2e","metadata":{},"webhook_url":"https://httpbin.org/post"}'

# 3. повтор с тем же Idempotency-Key -> тот же payment_id
# 4. GET /api/v1/payments/<id> -> через ~5 сек status != pending
# 5. RabbitMQ UI: очереди payments.new / payments.dlq
# 6. outbox в БД: SELECT status, count(*) FROM outbox GROUP BY status;
```

RabbitMQ UI: http://127.0.0.1:15672 (guest/guest).

## Локальный запуск без Docker

Нужны Postgres и RabbitMQ локально (или только infra из compose):

```bash
docker compose up -d postgres rabbitmq
cp .env.example .env
uv sync
uv run alembic upgrade head
uv run uvicorn app.main:app --reload
uv run python -m app.outbox_publisher   # отдельный терминал
uv run python -m app.consumer           # отдельный терминал
```
