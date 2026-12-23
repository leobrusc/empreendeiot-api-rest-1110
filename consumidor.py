from datetime import datetime

import storage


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


def processar_evento(evento):
    valido, motivo = validar_evento(evento)

    if not valido:
        storage.registrar_dlq(evento, motivo)
        return "invalido"

    inserido = storage.salvar_evento(evento)

    if not inserido:
        return "duplicado"

    return "processado"


def processar_lote(eventos):
    resultados = {
        "recebidos": len(eventos),
        "processados": 0,
        "duplicados": 0,
        "invalidos": 0
    }

    for evento in eventos:
        resultado = processar_evento(evento)

        if resultado == "processado":
            resultados["processados"] += 1
        elif resultado == "duplicado":
            resultados["duplicados"] += 1
        elif resultado == "invalido":
            resultados["invalidos"] += 1

    return resultados


if __name__ == "__main__":
    from simulador_iot import gerar_eventos

    storage.inicializar_banco()

    resultados = processar_lote(gerar_eventos())

    print("[CONSUMIDOR] Resultado do processamento:")
    print(resultados)
    print("[CONSUMIDOR] Resumo persistido:")
    print(storage.obter_resumo())
