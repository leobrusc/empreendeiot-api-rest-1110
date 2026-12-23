import storage
from iot.validator import validar_evento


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
