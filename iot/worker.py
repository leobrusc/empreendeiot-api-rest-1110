import logging

import storage

from iot.config import MAX_ATTEMPTS
from iot.validator import validar_evento
from messaging.rabbitmq import RabbitMQBroker


logger = logging.getLogger(__name__)


class IoTWorker:

    def __init__(self, broker):
        self.broker = broker

    def _encaminhar_falha_rabbitmq(
        self,
        delivery_tag,
        evento,
        erro
    ):
        retry_count = self.broker.get_retry_count(delivery_tag)
        proxima_tentativa = retry_count + 1

        if proxima_tentativa < MAX_ATTEMPTS:
            self.broker.publish_retry(
                evento,
                retry_count=proxima_tentativa
            )

            status = "retry_scheduled"

        else:
            self.broker.publish_dlq(
                evento,
                retry_count=proxima_tentativa,
                reason=str(erro)
            )

            status = "dlq"

        # O ACK só ocorre depois da publicação confirmada.
        self.broker.ack(delivery_tag)

        return {
            "status": status,
            "event_id": evento.get("event_id"),
            "retry_count": proxima_tentativa,
            "reason": str(erro)
        }

    def processar_proxima_mensagem(self):
        entrega = self.broker.consume()

        if entrega is None:
            return None

        delivery_tag, evento = entrega

        valido, motivo = validar_evento(evento)

        if not valido:
            try:
                if isinstance(self.broker, RabbitMQBroker):
                    retry_count = self.broker.get_retry_count(delivery_tag)

                    self.broker.publish_dlq(
                        evento,
                        retry_count=retry_count,
                        reason=motivo
                    )
                else:
                    storage.registrar_dlq(evento, motivo)

                self.broker.ack(delivery_tag)

                return {
                    "status": "invalid",
                    "event_id": evento.get("event_id"),
                    "motivo": motivo
                }

            except Exception:
                logger.exception("Falha ao encaminhar evento inválido")
                raise

        try:
            inserido = storage.salvar_evento(evento)

        except Exception as erro:
            if isinstance(self.broker, RabbitMQBroker):
                try:
                    return self._encaminhar_falha_rabbitmq(
                        delivery_tag,
                        evento,
                        erro
                    )
                except Exception:
                    logger.exception(
                        "Falha no encaminhamento de retry/DLQ"
                    )
                    raise

            self.broker.nack(delivery_tag, requeue=True)
            raise

        self.broker.ack(delivery_tag)

        return {
            "status": "processed" if inserido else "duplicate",
            "event_id": evento["event_id"]
        }
