from faststream.rabbit import RabbitBroker, RabbitQueue

from app.config import settings

payments_dlq = RabbitQueue(settings.payments_dlq, durable=True)
payments_queue = RabbitQueue(
    settings.payments_queue,
    durable=True,
    arguments={
        "x-dead-letter-exchange": "",
        "x-dead-letter-routing-key": settings.payments_dlq,
    },
)
broker = RabbitBroker(settings.rabbitmq_url)
