import unittest

from messaging.memory_broker import MemoryBroker


class TestMemoryBroker(unittest.TestCase):

    def setUp(self):
        self.broker = MemoryBroker()
        self.message = {
            "event_id": "evt-1110-001",
            "device_id": "sensor-1110"
        }

    def test_publish_and_consume(self):
        self.broker.publish(self.message)
        entrega = self.broker.consume()

        self.assertIsNotNone(entrega)
        self.assertEqual(entrega[1], self.message)
        self.assertEqual(self.broker.in_flight_size, 1)
        self.assertEqual(self.broker.queue_size, 0)

    def test_ack_confirma_mensagem(self):
        self.broker.publish(self.message)
        delivery_tag, _ = self.broker.consume()
        self.broker.ack(delivery_tag)

        self.assertEqual(self.broker.in_flight_size, 0)
        self.assertEqual(self.broker.queue_size, 0)

    def test_nack_com_requeue_permite_redelivery(self):
        self.broker.publish(self.message)
        delivery_tag, _ = self.broker.consume()
        self.broker.nack(delivery_tag, requeue=True)

        nova_entrega = self.broker.consume()

        self.assertIsNotNone(nova_entrega)
        self.assertEqual(nova_entrega[1], self.message)
        self.assertNotEqual(nova_entrega[0], delivery_tag)

    def test_nack_sem_requeue_encaminha_para_dlq(self):
        self.broker.publish(self.message)
        delivery_tag, _ = self.broker.consume()
        self.broker.nack(delivery_tag, requeue=False)

        self.assertEqual(self.broker.dlq_size, 1)
        self.assertEqual(self.broker.in_flight_size, 0)
        self.assertIsNone(self.broker.consume())

    def test_ack_com_identificador_invalido(self):
        with self.assertRaises(KeyError):
            self.broker.ack("delivery-inexistente")

    def test_limite_de_tres_tentativas_encaminha_para_dlq(self):
        self.broker.publish(self.message)

        for tentativa in range(3):
            delivery_tag, _ = self.broker.consume()
            self.broker.nack(delivery_tag, requeue=True)

        self.assertEqual(self.broker.queue_size, 0)
        self.assertEqual(self.broker.dlq_size, 1)

    def test_recuperacao_de_mensagem_abandonada(self):
        self.broker.publish(self.message)
        self.broker.consume()

        recuperadas = self.broker.recover_unacked()

        self.assertEqual(recuperadas, 1)
        self.assertEqual(self.broker.in_flight_size, 0)
        self.assertEqual(self.broker.queue_size, 1)

    def test_recuperacao_na_terceira_tentativa_encaminha_para_dlq(self):
        self.broker.publish(self.message)

        for tentativa in range(2):
            delivery_tag, _ = self.broker.consume()
            self.broker.nack(delivery_tag, requeue=True)

        self.broker.consume()
        recuperadas = self.broker.recover_unacked()

        self.assertEqual(recuperadas, 1)
        self.assertEqual(self.broker.queue_size, 0)
        self.assertEqual(self.broker.dlq_size, 1)

    def test_max_attempts_zero_e_rejeitado(self):
        with self.assertRaises(ValueError):
            MemoryBroker(max_attempts=0)


if __name__ == "__main__":
    unittest.main()
