import os
import json
import sqlite3
from pathlib import Path

DB_PATH = Path(
    os.getenv(
        "DB_PATH",
        str(Path(__file__).resolve().parent / "iot_pipeline.db")
    )
)

DB_PATH.parent.mkdir(parents=True, exist_ok=True)


def conectar():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def inicializar_banco():
    with conectar() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS eventos (
                event_id TEXT PRIMARY KEY,
                device_id TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                temperatura_c REAL NOT NULL,
                umidade_pct REAL NOT NULL
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS dlq (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                event_id TEXT,
                payload TEXT NOT NULL,
                motivo TEXT NOT NULL
            )
        """)


def salvar_evento(evento):
    with conectar() as conn:
        cursor = conn.execute("""
            INSERT OR IGNORE INTO eventos (
                event_id,
                device_id,
                timestamp,
                temperatura_c,
                umidade_pct
            ) VALUES (?, ?, ?, ?, ?)
        """, (
            evento["event_id"],
            evento["device_id"],
            evento["timestamp"],
            evento["temperatura_c"],
            evento["umidade_pct"]
        ))

        return cursor.rowcount == 1


def registrar_dlq(evento, motivo):
    with conectar() as conn:
        conn.execute("""
            INSERT INTO dlq (event_id, payload, motivo)
            VALUES (?, ?, ?)
        """, (
            evento.get("event_id"),
            json.dumps(evento, ensure_ascii=False),
            motivo
        ))


def obter_resumo():
    with conectar() as conn:
        total_processados = conn.execute(
            "SELECT COUNT(*) FROM eventos"
        ).fetchone()[0]

        total_dlq = conn.execute(
            "SELECT COUNT(*) FROM dlq"
        ).fetchone()[0]

        return {
            "eventos_processados": total_processados,
            "eventos_dlq": total_dlq
        }


def obter_agregacoes(limite_alerta=35.0):
    with conectar() as conn:
        resultado = conn.execute("""
            SELECT
                COUNT(*) AS total_eventos,
                ROUND(AVG(temperatura_c), 2) AS temperatura_media,
                ROUND(AVG(umidade_pct), 2) AS umidade_media,
                MAX(temperatura_c) AS temperatura_maxima,
                MIN(temperatura_c) AS temperatura_minima,
                SUM(
                    CASE WHEN temperatura_c > ? THEN 1 ELSE 0 END
                ) AS alertas_temperatura,
                COUNT(DISTINCT device_id) AS dispositivos_monitorados
            FROM eventos
        """, (limite_alerta,)).fetchone()

        return {
            "total_eventos": resultado["total_eventos"],
            "temperatura_media_c": resultado["temperatura_media"],
            "umidade_media_pct": resultado["umidade_media"],
            "temperatura_maxima_c": resultado["temperatura_maxima"],
            "temperatura_minima_c": resultado["temperatura_minima"],
            "alertas_temperatura": resultado["alertas_temperatura"] or 0,
            "dispositivos_monitorados": resultado["dispositivos_monitorados"]
        }
