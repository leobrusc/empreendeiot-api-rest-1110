FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt \
    && groupadd --system appuser \
    && useradd --system --gid appuser --no-create-home appuser

# Copiar os módulos da aplicação
COPY --chown=appuser:appuser app.py .
COPY --chown=appuser:appuser storage.py .
COPY --chown=appuser:appuser consumidor.py .
COPY --chown=appuser:appuser simulador_iot.py .
COPY --chown=appuser:appuser worker_main.py .
COPY --chown=appuser:appuser iot/ ./iot/
COPY --chown=appuser:appuser messaging/ ./messaging/

# Permitir persistência do banco SQLite pelo usuário da aplicação
RUN mkdir -p /app/data \
    && chown -R appuser:appuser /app

USER appuser

EXPOSE 8080

CMD ["python", "app.py"]
