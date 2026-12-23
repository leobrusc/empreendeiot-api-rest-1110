from datetime import datetime


def validar_evento(evento):
    campos_obrigatorios = [
        "event_id",
        "device_id",
        "timestamp",
        "temperatura_c",
        "umidade_pct"
    ]

    if not isinstance(evento, dict):
        return False, "Evento deve ser um objeto JSON"

    for campo in campos_obrigatorios:
        if campo not in evento:
            return False, f"Campo obrigatório ausente: {campo}"

    if not isinstance(evento["event_id"], str) or not evento["event_id"]:
        return False, "event_id inválido"

    if not isinstance(evento["device_id"], str) or not evento["device_id"]:
        return False, "device_id inválido"

    try:
        datetime.fromisoformat(evento["timestamp"])
    except (ValueError, TypeError):
        return False, "timestamp inválido"

    for campo in ["temperatura_c", "umidade_pct"]:
        valor = evento[campo]

        if isinstance(valor, bool) or not isinstance(valor, (int, float)):
            return False, f"{campo} deve ser numérico"

    if not 0 <= evento["umidade_pct"] <= 100:
        return False, "umidade_pct fora do intervalo permitido (0 a 100)"

    if not -50 <= evento["temperatura_c"] <= 100:
        return False, "temperatura_c fora do intervalo permitido (-50 a 100)"

    return True, None
