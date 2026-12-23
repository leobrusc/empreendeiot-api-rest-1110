from abc import ABC, abstractmethod
from typing import Any


class MessageBroker(ABC):

    @abstractmethod
    def publish(self, message: dict[str, Any]) -> None:
        pass

    @abstractmethod
    def consume(self) -> Any:
        pass

    @abstractmethod
    def ack(self, delivery_tag: Any) -> None:
        pass

    @abstractmethod
    def nack(self, delivery_tag: Any, requeue: bool = True) -> None:
        pass
