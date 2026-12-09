import unittest

from app import app


class TestApiRestAluno1110(unittest.TestCase):

    def setUp(self):
        self.client = app.test_client()

    def test_health_returns_200_and_identifies_student(self):
        response = self.client.get("/health")

        self.assertEqual(response.status_code, 200)

        data = response.get_json()
        self.assertEqual(data["status"], "ok")

        # Falha proposital para demonstrar a barreira de CI.
        self.assertEqual(data["aluno_id"], "0000")

        self.assertEqual(data["service"], "api-rest-aluno-1110")

    def test_put_without_nome_returns_400(self):
        response = self.client.put(
            "/api/v1/devices/1110",
            json={}
        )

        self.assertEqual(response.status_code, 400)

        data = response.get_json()
        self.assertEqual(data["device_id"], "1110")
        self.assertIn("nome", data["error"])

    def test_put_with_valid_nome_returns_200(self):
        response = self.client.put(
            "/api/v1/devices/1110",
            json={"nome": "Sensor sala 1110"}
        )

        self.assertEqual(response.status_code, 200)

        data = response.get_json()
        self.assertEqual(data["status"], "success")
        self.assertEqual(data["device_id"], "1110")
        self.assertEqual(data["nome"], "Sensor sala 1110")


if __name__ == "__main__":
    unittest.main(verbosity=2)
