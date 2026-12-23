from collections import deque
from copy import deepcopy
from uuid import uuid4

from messaging.broker import MessageBroker


class MemoryBroker(MessageBroker):

    def __init__(self, max_attempts=3):
        if max_attempts < 1:
            raise ValueError("max_attempts deve ser maior que zero")

        self.max_attempts = max_attempts
        self._queue = deque()
        self._in_flight = {}
        self._attempts = {}
        self._dlq = []

    def publish(self, message):
        event_id = message["event_id"]

        self._attempts.setdefault(event_id, 0)
        self._queue.append(deepcopy(message))

    def consume(self):
        if not self._queue:
            return None

        message = self._queue.popleft()
        event_id = message["event_id"]

        self._attempts[event_id] += 1
        delivery_tag = str(uuid4())

        self._in_flight[delivery_tag] = message

        return delivery_tag, deepcopy(message)

    def ack(self, delivery_tag):
        if delivery_tag not in self._in_flight:
            raise KeyError("delivery_tag não encontrado")

        message = self._in_flight.pop(delivery_tag)
        self._attempts.pop(message["event_id"], None)

    def nack(self, delivery_tag, requeue=True):
        if delivery_tag not in self._in_flight:
            raise KeyError("delivery_tag não encontrado")

        message = self._in_flight.pop(delivery_tag)
        event_id = message["event_id"]

        if requeue and self._attempts[event_id] < self.max_attempts:
            self._queue.appendleft(message)
        else:
            self._dlq.append(message)

    def recover_unacked(self):
        abandoned = list(self._in_flight.items())

        for delivery_tag, message in abandoned:
            self.nack(delivery_tag, requeue=True)

        return len(abandoned)

    @property
    def queue_size(self):
        return len(self._queue)

    @property
    def in_flight_size(self):
        return len(self._in_flight)

    @property
    def dlq_size(self):
        return len(self._dlq)
