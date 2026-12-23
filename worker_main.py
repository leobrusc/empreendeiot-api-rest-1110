
import logging
import random
import signal
import time

import storage

from messaging.rabbitmq import RabbitMQBroker
from iot.worker import IoTWorker


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s"
)

logger = logging.getLogger("empreendeiot.worker")

executando = True

BACKOFF_INICIAL = 2
BACKOFF_MAXIMO = 30


def solicitar_encerramento(signum, frame):
    global executando
    logger.info("Sinal %s recebido. Encerrando worker.", signum)
    executando = False


def conexao_disponivel(broker):
    return (
        broker.connection is not None
        and broker.connection.is_open
        and broker.channel is not None
        and broker.channel.is_open
    )


def conectar_com_retry(broker):
    tentativa = 0

    while executando:
        try:
            if conexao_disponivel(broker):
                return True

            broker.close()
            broker.connect()

            logger.info("Worker conectado ao RabbitMQ.")
            return True

        except Exception:
            tentativa += 1

            espera = min(
                BACKOFF_INICIAL * (2 ** (tentativa - 1)),
                BACKOFF_MAXIMO
            )

            espera *= random.uniform(0.8, 1.2)

            logger.exception(
                "Falha ao conectar ao RabbitMQ. "
                "Tentativa %s. Nova tentativa em %.1f segundos.",
                tentativa,
                espera
            )

            if executando:
                time.sleep(espera)

    return False


def main():
    global executando

    signal.signal(signal.SIGTERM, solicitar_encerramento)
    signal.signal(signal.SIGINT, solicitar_encerramento)

    storage.inicializar_banco()

    broker = RabbitMQBroker()
    worker = IoTWorker(broker)

    try:
        while executando:

            if not conectar_com_retry(broker):
                break

            try:
                resultado = worker.processar_proxima_mensagem()

                if resultado is None:
                    time.sleep(1)
                else:
                    logger.info(
                        "Resultado do processamento: %s",
                        resultado
                    )

            except Exception:
                logger.exception(
                    "Erro no processamento da mensagem."
                )

                if not conexao_disponivel(broker):
                    logger.warning(
                        "Conexão AMQP indisponível. "
                        "Iniciando recuperação."
                    )

                    continue

                time.sleep(2)

    finally:
        broker.close()
        logger.info("Worker encerrado.")


if __name__ == "__main__":
    main()
