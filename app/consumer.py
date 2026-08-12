import asyncio
import logging
import random
import uuid
from datetime import UTC, datetime

from faststream import FastStream

from app.broker import broker, payments_queue
from app.db import SessionLocal
from app.models import Payment, PaymentStatus

logger = logging.getLogger(__name__)

app = FastStream(broker)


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
        if payment.status != PaymentStatus.pending:
            logger.info(
                "skip payment_id=%s status=%s", payment_id, payment.status.value
            )
            return

        status = await emulate_gateway()
        payment.status = status
        payment.processed_at = datetime.now(UTC)
        await session.commit()
        logger.info("payment_id=%s -> %s", payment_id, status.value)


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    asyncio.run(app.run())


if __name__ == "__main__":
    main()
