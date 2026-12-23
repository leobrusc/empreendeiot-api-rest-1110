import json
import uuid
from datetime import datetime, timezone


DEVICE_ID = "sensor-1110"


def timestamp_utc():
    return datetime.now(timezone.utc).isoformat()


def criar_evento(temperatura, umidade):
    return {
        "event_id": str(uuid.uuid4()),
        "device_id": DEVICE_ID,
        "timestamp": timestamp_utc(),
        "temperatura_c": temperatura,
        "umidade_pct": umidade
    }


def gerar_eventos():
    eventos_validos = [
        criar_evento(24.5, 55.0),
        criar_evento(25.1, 54.0),
        criar_evento(39.2, 52.0),
        criar_evento(26.0, 53.0),
        criar_evento(27.3, 51.0)
    ]

    # Reutiliza exatamente o event_id do evento E3.
    evento_duplicado = eventos_validos[2].copy()

    # Evento inválido: temperatura deve ser numérica.
    evento_invalido = criar_evento("temperatura_indisponivel", 50.0)

    return eventos_validos + [evento_duplicado, evento_invalido]


if __name__ == "__main__":
    eventos = gerar_eventos()

    for indice, evento in enumerate(eventos, start=1):
        print(
            f"[INGESTAO] Mensagem {indice}: "
            f"{json.dumps(evento, ensure_ascii=False)}"
        )
