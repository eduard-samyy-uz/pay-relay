# pay-relay

Асинхронный микросервис приёма и обработки платежей.

Стек: FastAPI, PostgreSQL, RabbitMQ (FastStream), SQLAlchemy 2.0, Alembic, Docker.

## Быстрый старт

```bash
cp .env.example .env
docker compose up -d postgres
uv sync
uv run alembic upgrade head
uv run uvicorn app.main:app --reload
```

Проверка:

```bash
curl http://127.0.0.1:8000/health
```

## Статус

Есть модели `payments` / `outbox` и миграции. API платежей — следующим шагом.
