import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import storage
from iot.worker import IoTWorker
from messaging.memory_broker import MemoryBroker


class TestWorkerIntegracao(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "test_worker.db"

        self.db_patcher = patch.object(storage, "DB_PATH", self.db_path)
        self.db_patcher.start()

        storage.inicializar_banco()

        self.broker = MemoryBroker()
        self.worker = IoTWorker(self.broker)

        self.evento = {
            "event_id": "evt-1110-worker-001",
            "device_id": "sensor-1110",
            "timestamp": "2026-12-23T10:00:00+00:00",
            "temperatura_c": 25.5,
            "umidade_pct": 60.0
        }

    def tearDown(self):
        self.db_patcher.stop()
        self.temp_dir.cleanup()

    def test_evento_valido_persistido_e_confirmado(self):
        self.broker.publish(self.evento)

        resultado = self.worker.processar_proxima_mensagem()

        self.assertEqual(resultado["status"], "processed")
        self.assertEqual(storage.obter_resumo()["eventos_processados"], 1)
        self.assertEqual(self.broker.in_flight_size, 0)

    def test_evento_duplicado_confirmado_sem_reinsercao(self):
        self.broker.publish(self.evento)
        primeiro = self.worker.processar_proxima_mensagem()

        self.broker.publish(self.evento)
        segundo = self.worker.processar_proxima_mensagem()

        self.assertEqual(primeiro["status"], "processed")
        self.assertEqual(segundo["status"], "duplicate")
        self.assertEqual(storage.obter_resumo()["eventos_processados"], 1)
        self.assertEqual(self.broker.in_flight_size, 0)

    def test_evento_invalido_registrado_na_dlq_e_confirmado(self):
        evento_invalido = self.evento.copy()
        evento_invalido["temperatura_c"] = "temperatura_invalida"

        self.broker.publish(evento_invalido)
        resultado = self.worker.processar_proxima_mensagem()

        resumo = storage.obter_resumo()

        self.assertEqual(resultado["status"], "invalid")
        self.assertEqual(resumo["eventos_dlq"], 1)
        self.assertEqual(self.broker.in_flight_size, 0)

    def test_falha_de_persistencia_executa_nack_com_requeue(self):
        self.broker.publish(self.evento)

        with patch.object(
            storage,
            "salvar_evento",
            side_effect=RuntimeError("Falha simulada no banco")
        ):
            with self.assertRaisesRegex(RuntimeError, "Falha simulada"):
                self.worker.processar_proxima_mensagem()

        self.assertEqual(self.broker.in_flight_size, 0)
        self.assertEqual(self.broker.queue_size, 1)
        self.assertEqual(self.broker.dlq_size, 0)


if __name__ == "__main__":
    unittest.main()
