FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# Instalar dependências aproveitando o cache de camadas
COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt \
    && groupadd --system appuser \
    && useradd --system --gid appuser --no-create-home appuser

# Copiar somente o código necessário
COPY --chown=appuser:appuser app.py .

# Executar sem privilégios de root
USER appuser

EXPOSE 8080

CMD ["python", "app.py"]
