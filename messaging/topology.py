import os

from iot.config import RETRY_DELAY_MS


def declarar_topologia(channel):
    exchange_dlx = os.getenv("RABBITMQ_DLX", "iot.dlx")
    fila_principal = os.getenv("RABBITMQ_QUEUE", "iot.events")
    fila_retry = os.getenv("RABBITMQ_RETRY_QUEUE", "iot.retry")
    fila_dlq = os.getenv("RABBITMQ_DLQ", "iot.dlq")

    routing_retry = "iot.retry"
    routing_dlq = "iot.dead"

    channel.exchange_declare(
        exchange=exchange_dlx,
        exchange_type="direct",
        durable=True
    )

    channel.queue_declare(
        queue=fila_principal,
        durable=True,
        arguments={
            "x-dead-letter-exchange": exchange_dlx,
            "x-dead-letter-routing-key": routing_dlq
        }
    )

    channel.queue_declare(
        queue=fila_retry,
        durable=True,
        arguments={
            "x-message-ttl": RETRY_DELAY_MS,
            "x-dead-letter-exchange": "",
            "x-dead-letter-routing-key": fila_principal
        }
    )

    channel.queue_declare(
        queue=fila_dlq,
        durable=True
    )

    channel.queue_bind(
        exchange=exchange_dlx,
        queue=fila_retry,
        routing_key=routing_retry
    )

    channel.queue_bind(
        exchange=exchange_dlx,
        queue=fila_dlq,
        routing_key=routing_dlq
    )
