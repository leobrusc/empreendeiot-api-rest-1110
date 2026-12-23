import unittest
from dataclasses import FrozenInstanceError

from iot.contracts import IoTMessage


class TestIoTMessage(unittest.TestCase):

    def setUp(self):
        self.evento = {
            "event_id": "evt-1110-001",
            "device_id": "sensor-1110",
            "timestamp": "2026-12-23T10:00:00+00:00",
            "temperatura_c": 25.5,
            "umidade_pct": 60.0
        }

    def test_from_dict(self):
        mensagem = IoTMessage.from_dict(self.evento)

        self.assertEqual(mensagem.event_id, "evt-1110-001")
        self.assertEqual(mensagem.device_id, "sensor-1110")
        self.assertEqual(mensagem.schema_version, "1.0")

    def test_to_dict(self):
        mensagem = IoTMessage.from_dict(self.evento)

        resultado = mensagem.to_dict()

        self.assertEqual(resultado["event_id"], self.evento["event_id"])
        self.assertEqual(resultado["temperatura_c"], 25.5)
        self.assertEqual(resultado["schema_version"], "1.0")

    def test_schema_version_personalizada(self):
        evento = self.evento.copy()
        evento["schema_version"] = "2.0"

        mensagem = IoTMessage.from_dict(evento)

        self.assertEqual(mensagem.schema_version, "2.0")

    def test_mensagem_imutavel(self):
        mensagem = IoTMessage.from_dict(self.evento)

        with self.assertRaises(FrozenInstanceError):
            mensagem.event_id = "evt-alterado"


if __name__ == "__main__":
    unittest.main()
