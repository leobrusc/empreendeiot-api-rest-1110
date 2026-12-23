import unittest

from iot.validator import validar_evento


class TestValidadorEvento(unittest.TestCase):

    def setUp(self):
        self.evento_valido = {
            "event_id": "evt-1110-001",
            "device_id": "sensor-1110",
            "timestamp": "2026-12-23T10:00:00+00:00",
            "temperatura_c": 25.5,
            "umidade_pct": 60.0
        }

    def test_evento_valido(self):
        self.assertEqual(validar_evento(self.evento_valido), (True, None))

    def test_evento_deve_ser_dicionario(self):
        valido, motivo = validar_evento([])
        self.assertFalse(valido)
        self.assertEqual(motivo, "Evento deve ser um objeto JSON")

    def test_campo_obrigatorio_ausente(self):
        evento = self.evento_valido.copy()
        del evento["event_id"]
        valido, motivo = validar_evento(evento)
        self.assertFalse(valido)
        self.assertEqual(motivo, "Campo obrigatório ausente: event_id")

    def test_timestamp_invalido(self):
        evento = self.evento_valido.copy()
        evento["timestamp"] = "data-invalida"
        valido, motivo = validar_evento(evento)
        self.assertFalse(valido)
        self.assertEqual(motivo, "timestamp inválido")

    def test_valor_booleano_nao_e_numerico(self):
        evento = self.evento_valido.copy()
        evento["temperatura_c"] = True
        valido, motivo = validar_evento(evento)
        self.assertFalse(valido)
        self.assertEqual(motivo, "temperatura_c deve ser numérico")

    def test_umidade_fora_do_intervalo(self):
        evento = self.evento_valido.copy()
        evento["umidade_pct"] = 101
        valido, motivo = validar_evento(evento)
        self.assertFalse(valido)
        self.assertEqual(
            motivo,
            "umidade_pct fora do intervalo permitido (0 a 100)"
        )

    def test_temperatura_fora_do_intervalo(self):
        evento = self.evento_valido.copy()
        evento["temperatura_c"] = 101
        valido, motivo = validar_evento(evento)
        self.assertFalse(valido)
        self.assertEqual(
            motivo,
            "temperatura_c fora do intervalo permitido (-50 a 100)"
        )


if __name__ == "__main__":
    unittest.main()
