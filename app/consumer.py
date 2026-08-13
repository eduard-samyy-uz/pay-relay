import asyncio
import logging
import random
import uuid
from datetime import UTC, datetime

from faststream import FastStream
from faststream.exceptions import RejectMessage

from app.broker import broker, payments_dlq, payments_queue
from app.db import SessionLocal
from app.models import Payment, PaymentStatus
from app.webhook import send_webhook

logger = logging.getLogger(__name__)

app = FastStream(broker)


@app.after_startup
async def declare_queues() -> None:
    await broker.declare_queue(payments_dlq)
    await broker.declare_queue(payments_queue)


async def emulate_gateway() -> PaymentStatus:
    delay = random.uniform(2.0, 5.0)
    await asyncio.sleep(delay)
    if random.random() < 0.9:
        return PaymentStatus.succeeded
    return PaymentStatus.failed


@broker.subscriber(payments_queue)
async def process_payment(message: dict) -> None:
    payment_id = uuid.UUID(message["payment_id"])
    logger.info("processing payment_id=%s", payment_id)

    async with SessionLocal() as session:
        payment = await session.get(Payment, payment_id)
        if payment is None:
            logger.warning("payment not found id=%s", payment_id)
            return

        if payment.status == PaymentStatus.pending:
            status = await emulate_gateway()
            payment.status = status
            payment.processed_at = datetime.now(UTC)
            await session.commit()
            logger.info("payment_id=%s -> %s", payment_id, status.value)
        else:
            logger.info(
                "payment_id=%s already %s, sending webhook",
                payment_id,
                payment.status.value,
            )

        payload = {
            "payment_id": str(payment.id),
            "status": payment.status.value,
            "amount": str(payment.amount),
            "currency": payment.currency.value,
            "processed_at": (
                payment.processed_at.isoformat() if payment.processed_at else None
            ),
        }
        webhook_url = payment.webhook_url

    try:
        await send_webhook(webhook_url, payload)
    except Exception:
        logger.exception("webhook finally failed payment_id=%s", payment_id)
        raise RejectMessage() from None


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    asyncio.run(app.run())


if __name__ == "__main__":
    main()
