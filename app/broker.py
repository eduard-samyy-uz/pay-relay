from faststream.rabbit import RabbitBroker, RabbitQueue

from app.config import settings

payments_queue = RabbitQueue(settings.payments_queue, durable=True)
broker = RabbitBroker(settings.rabbitmq_url)
