import json
import os

import pika
from dotenv import load_dotenv

from messaging.broker import MessageBroker
from messaging.topology import declarar_topologia


load_dotenv()

class RabbitMQBroker(MessageBroker):

    def __init__(self, url=None, queue_name=None):
        self.url = url or os.getenv("RABBITMQ_URL")

        if not self.url:
            user = os.getenv("RABBITMQ_USER")
            password = os.getenv("RABBITMQ_PASSWORD")
            host = os.getenv("RABBITMQ_HOST", "localhost")
            port = os.getenv("RABBITMQ_PORT", "5672")

            if not user or not password:
                raise ValueError(
                    "RABBITMQ_USER e RABBITMQ_PASSWORD "
                    "devem ser configurados."
                )

            self.url = f"amqp://{user}:{password}@{host}:{port}/%2F"

        self.queue_name = queue_name or os.getenv(
            "RABBITMQ_QUEUE",
            "iot.events"
        )

        self.retry_exchange = os.getenv("RABBITMQ_DLX", "iot.dlx")
        self.retry_routing_key = "iot.retry"
        self.dlq_routing_key = "iot.dead"

        self.connection = None
        self.channel = None
        self._delivery_headers = {}

    def connect(self):
        parameters = pika.URLParameters(self.url)
        self.connection = pika.BlockingConnection(parameters)
        self.channel = self.connection.channel()
        self.channel.confirm_delivery()

        declarar_topologia(self.channel)

    def _verificar_conexao(self):
        if not self.channel or not self.channel.is_open:
            raise RuntimeError("Broker RabbitMQ não está conectado")

    def _publicar(
        self,
        exchange,
        routing_key,
        message,
        retry_count=0
    ):
        self._verificar_conexao()

        properties = pika.BasicProperties(
            delivery_mode=2,
            content_type="application/json",
            headers={"x-retry-count": retry_count}
        )

        self.channel.basic_publish(
            exchange=exchange,
            routing_key=routing_key,
            body=json.dumps(message).encode("utf-8"),
            properties=properties,
            mandatory=True
        )

        return True

    def publish(self, message):
        return self._publicar(
            exchange="",
            routing_key=self.queue_name,
            message=message
        )

    def publish_retry(self, message, retry_count):
        return self._publicar(
            exchange=self.retry_exchange,
            routing_key=self.retry_routing_key,
            message=message,
            retry_count=retry_count
        )

    def publish_dlq(self, message, retry_count, reason=None):
        payload = {
            "event": message,
            "retry_count": retry_count,
            "reason": reason
        }

        return self._publicar(
            exchange=self.retry_exchange,
            routing_key=self.dlq_routing_key,
            message=payload,
            retry_count=retry_count
        )

    def consume(self):
        self._verificar_conexao()

        method, properties, body = self.channel.basic_get(
            queue=self.queue_name,
            auto_ack=False
        )

        if method is None:
            return None

        try:
            message = json.loads(body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            self.channel.basic_nack(
                delivery_tag=method.delivery_tag,
                requeue=False
            )
            raise ValueError("Mensagem recebida contém JSON inválido")

        self._delivery_headers[method.delivery_tag] = (
            properties.headers or {}
        )

        return method.delivery_tag, message

    def get_retry_count(self, delivery_tag):
        headers = self._delivery_headers.get(delivery_tag, {})
        return int(headers.get("x-retry-count", 0))

    def ack(self, delivery_tag):
        self._verificar_conexao()
        self.channel.basic_ack(delivery_tag=delivery_tag)
        self._delivery_headers.pop(delivery_tag, None)

    def nack(self, delivery_tag, requeue=True):
        self._verificar_conexao()
        self.channel.basic_nack(
            delivery_tag=delivery_tag,
            requeue=requeue
        )
        self._delivery_headers.pop(delivery_tag, None)

    def close(self):
        if self.channel and self.channel.is_open:
            self.channel.close()

        if self.connection and self.connection.is_open:
            self.connection.close()
