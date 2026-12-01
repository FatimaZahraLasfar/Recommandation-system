# Étape 1 : installation des dépendances figées dans un préfixe isolé
FROM python:3.11-slim AS builder
WORKDIR /build
COPY requirements.txt .
RUN pip install --no-cache-dir --default-timeout=300 --retries=10 --prefix=/install -r requirements.txt
# Étape 2 : image d'exécution minimale, utilisateur non-root, aucune donnée ni secret
FROM python:3.11-slim
ENV PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/src
RUN useradd --create-home --uid 1000 app
WORKDIR /app
COPY --from=builder /install /usr/local
COPY --chown=app:app src ./src
COPY --chown=app:app scripts ./scripts
COPY --chown=app:app params.yaml ./
RUN mkdir -p data models metrics figures reports logs serving && chown -R app:app /app
USER app
EXPOSE 8000
HEALTHCHECK --interval=15s --timeout=3s --retries=5 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')"
CMD ["uvicorn", "reco.api:app", "--host", "0.0.0.0", "--port", "8000"]
