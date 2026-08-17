import asyncio
import logging
from datetime import UTC, datetime

from sqlalchemy import select

from app.broker import broker, payments_dlq, payments_queue
from app.config import settings
from app.db import SessionLocal
from app.models import OutboxMessage, OutboxStatus

logger = logging.getLogger(__name__)

BATCH_SIZE = 20


async def publish_batch() -> int:
    async with SessionLocal() as session:
        result = await session.scalars(
            select(OutboxMessage)
            .where(OutboxMessage.status == OutboxStatus.pending)
            .order_by(OutboxMessage.created_at)
            .limit(BATCH_SIZE)
            .with_for_update(skip_locked=True)
        )
        messages = list(result)
        if not messages:
            return 0

        now = datetime.now(UTC)
        for message in messages:
            await broker.publish(message.payload, queue=payments_queue)
            message.status = OutboxStatus.published
            message.published_at = now
            logger.info(
                "published outbox id=%s type=%s", message.id, message.event_type
            )

        await session.commit()
        return len(messages)


async def run() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    while True:
        try:
            await broker.connect()
            break
        except Exception:
            logger.exception("rabbitmq connect failed, retrying")
            await asyncio.sleep(2)

    await broker.declare_queue(payments_dlq)
    await broker.declare_queue(payments_queue)
    logger.info(
        "outbox publisher started, queue=%s dlq=%s",
        settings.payments_queue,
        settings.payments_dlq,
    )

    try:
        while True:
            try:
                published = await publish_batch()
                if published == 0:
                    await asyncio.sleep(settings.outbox_poll_interval)
            except Exception:
                logger.exception("publish batch failed")
                await asyncio.sleep(settings.outbox_poll_interval)
    finally:
        await broker.stop()


def main() -> None:
    asyncio.run(run())


if __name__ == "__main__":
    main()
