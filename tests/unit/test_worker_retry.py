import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import storage
from iot.worker import IoTWorker
from messaging.rabbitmq import RabbitMQBroker


class TestWorkerRetry(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "worker_retry.db"

        self.db_patcher = patch.object(storage, "DB_PATH", self.db_path)
        self.db_patcher.start()
        storage.inicializar_banco()

        self.broker = Mock(spec=RabbitMQBroker)
        self.broker.get_retry_count.return_value = 0

        self.worker = IoTWorker(self.broker)

        self.evento = {
            "event_id": "evt-1110-retry-test",
            "device_id": "sensor-1110",
            "timestamp": "2026-12-23T10:00:00+00:00",
            "temperatura_c": 25.5,
            "umidade_pct": 60.0
        }

        self.broker.consume.return_value = (123, self.evento)

    def tearDown(self):
        self.db_patcher.stop()
        self.temp_dir.cleanup()

    def test_primeira_falha_publica_retry_um(self):
        self.broker.get_retry_count.return_value = 0

        with patch.object(
            storage,
            "salvar_evento",
            side_effect=RuntimeError("Falha simulada")
        ):
            resultado = self.worker.processar_proxima_mensagem()

        self.assertEqual(resultado["status"], "retry_scheduled")
        self.broker.publish_retry.assert_called_once_with(
            self.evento,
            retry_count=1
        )
        self.broker.ack.assert_called_once_with(123)
        self.broker.publish_dlq.assert_not_called()

    def test_segunda_falha_publica_retry_dois(self):
        self.broker.get_retry_count.return_value = 1

        with patch.object(
            storage,
            "salvar_evento",
            side_effect=RuntimeError("Falha simulada")
        ):
            resultado = self.worker.processar_proxima_mensagem()

        self.assertEqual(resultado["status"], "retry_scheduled")
        self.broker.publish_retry.assert_called_once_with(
            self.evento,
            retry_count=2
        )
        self.broker.ack.assert_called_once_with(123)
        self.broker.publish_dlq.assert_not_called()

    def test_terceira_falha_publica_dlq(self):
        self.broker.get_retry_count.return_value = 2

        with patch.object(
            storage,
            "salvar_evento",
            side_effect=RuntimeError("Banco indisponível")
        ):
            resultado = self.worker.processar_proxima_mensagem()

        self.assertEqual(resultado["status"], "dlq")
        self.broker.publish_dlq.assert_called_once_with(
            self.evento,
            retry_count=3,
            reason="Banco indisponível"
        )
        self.broker.publish_retry.assert_not_called()
        self.broker.ack.assert_called_once_with(123)

    def test_falha_publicacao_retry_nao_confirma_original(self):
        self.broker.get_retry_count.return_value = 0
        self.broker.publish_retry.side_effect = RuntimeError(
            "RabbitMQ indisponível"
        )

        with patch.object(
            storage,
            "salvar_evento",
            side_effect=RuntimeError("Falha no banco")
        ):
            with self.assertRaisesRegex(
                RuntimeError,
                "RabbitMQ indisponível"
            ):
                self.worker.processar_proxima_mensagem()

        self.broker.ack.assert_not_called()

    def test_evento_invalido_publica_dlq_e_confirma(self):
        evento_invalido = self.evento.copy()
        evento_invalido["temperatura_c"] = "invalida"

        self.broker.consume.return_value = (123, evento_invalido)

        resultado = self.worker.processar_proxima_mensagem()

        self.assertEqual(resultado["status"], "invalid")
        self.broker.publish_dlq.assert_called_once()
        self.broker.ack.assert_called_once_with(123)

    def test_falha_publicacao_dlq_nao_confirma_original(self):
        evento_invalido = self.evento.copy()
        evento_invalido["temperatura_c"] = "invalida"

        self.broker.consume.return_value = (123, evento_invalido)
        self.broker.publish_dlq.side_effect = RuntimeError(
            "Falha ao publicar DLQ"
        )

        with self.assertRaisesRegex(
            RuntimeError,
            "Falha ao publicar DLQ"
        ):
            self.worker.processar_proxima_mensagem()

        self.broker.ack.assert_not_called()


if __name__ == "__main__":
    unittest.main()
