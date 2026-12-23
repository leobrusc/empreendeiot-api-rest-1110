from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class IoTMessage:
    event_id: str
    device_id: str
    timestamp: str
    temperatura_c: float
    umidade_pct: float
    schema_version: str = "1.0"

    @classmethod
    def from_dict(cls, evento: dict[str, Any]):
        return cls(
            event_id=evento["event_id"],
            device_id=evento["device_id"],
            timestamp=evento["timestamp"],
            temperatura_c=evento["temperatura_c"],
            umidade_pct=evento["umidade_pct"],
            schema_version=evento.get("schema_version", "1.0")
        )

    def to_dict(self):
        return {
            "event_id": self.event_id,
            "device_id": self.device_id,
            "timestamp": self.timestamp,
            "temperatura_c": self.temperatura_c,
            "umidade_pct": self.umidade_pct,
            "schema_version": self.schema_version
        }
