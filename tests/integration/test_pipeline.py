import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import storage
from consumidor import processar_evento


class TestPipelineIntegracao(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "test_pipeline.db"

        self.db_patcher = patch.object(storage, "DB_PATH", self.db_path)
        self.db_patcher.start()

        storage.inicializar_banco()

        self.evento = {
            "event_id": "evt-1110-integration-001",
            "device_id": "sensor-1110",
            "timestamp": "2026-12-23T10:00:00+00:00",
            "temperatura_c": 25.5,
            "umidade_pct": 60.0
        }

    def tearDown(self):
        self.db_patcher.stop()
        self.temp_dir.cleanup()

    def test_evento_valido_persistido(self):
        resultado = processar_evento(self.evento)

        self.assertEqual(resultado, "processado")
        resumo = storage.obter_resumo()
        self.assertEqual(resumo["eventos_processados"], 1)
        self.assertEqual(resumo["eventos_dlq"], 0)

    def test_evento_duplicado_nao_e_reinserido(self):
        primeiro = processar_evento(self.evento)
        segundo = processar_evento(self.evento)

        self.assertEqual(primeiro, "processado")
        self.assertEqual(segundo, "duplicado")

        resumo = storage.obter_resumo()
        self.assertEqual(resumo["eventos_processados"], 1)

    def test_evento_invalido_registrado_na_dlq(self):
        evento_invalido = self.evento.copy()
        evento_invalido["temperatura_c"] = "temperatura_invalida"

        resultado = processar_evento(evento_invalido)

        self.assertEqual(resultado, "invalido")

        resumo = storage.obter_resumo()
        self.assertEqual(resumo["eventos_processados"], 0)
        self.assertEqual(resumo["eventos_dlq"], 1)


if __name__ == "__main__":
    unittest.main()
