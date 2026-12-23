from flask import Flask, jsonify, request

import storage

app = Flask(__name__)

ALUNO_ID = "1110"
SERVICE_NAME = f"api-rest-aluno-{ALUNO_ID}"


@app.route("/health", methods=["GET"])
def health():
    return jsonify({
        "status": "ok",
        "service": SERVICE_NAME,
        "aluno_id": ALUNO_ID
    }), 200


@app.route("/api/v1/devices/<device_id>", methods=["PUT"])
def update_device(device_id):

    if not request.is_json:
        return jsonify({
            "error": "Content-Type deve ser application/json"
        }), 400

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "error": "Corpo JSON inválido"
        }), 400

    nome = data.get("nome")

    if not isinstance(nome, str) or not nome.strip():
        return jsonify({
            "error": "Campo obrigatório ausente ou inválido: nome",
            "device_id": device_id
        }), 400

    return jsonify({
        "status": "success",
        "message": "Requisição validada com sucesso",
        "device_id": device_id,
        "nome": nome.strip(),
        "service": SERVICE_NAME
    }), 200


@app.route("/api/v1/pipeline/summary", methods=["GET"])
def pipeline_summary():
    resumo = storage.obter_resumo()
    agregacoes = storage.obter_agregacoes()

    return jsonify({
        "status": "success",
        "service": SERVICE_NAME,
        "aluno_id": ALUNO_ID,
        "pipeline": resumo,
        "agregacoes": agregacoes
    }), 200


if __name__ == "__main__":
    storage.inicializar_banco()
    app.run(host="0.0.0.0", port=8080, debug=False)
