# ---------- Etapa 1: builder (instala dependencias) ----------
FROM python:3.12-alpine3.23 AS builder
WORKDIR /build
COPY requirements.txt .
# --prefix=/install: dejamos todo en una carpeta aislada para copiarla a la etapa final
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

# ---------- Etapa 2: imagen final (runtime) ----------
FROM python:3.12-alpine3.23
# Parchea paquetes del SO (reduce CVEs que Trivy podría marcar)
# DL3017 (no usar apk upgrade) se ignora a propósito: parchear paquetes del SO reduce CVEs que Trivy bloquearía.
# hadolint ignore=DL3017
RUN apk upgrade --no-cache \
 && addgroup -S -g 10001 app \
 && adduser  -S -u 10001 -G app -H -s /sbin/nologin app
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1
WORKDIR /app
COPY --from=builder /install /usr/local
COPY --chown=10001:10001 app.py .
USER 10001
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s --retries=3 \
  CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=2)"]
CMD ["gunicorn", "--bind", "0.0.0.0:8000", "--workers", "2", "--access-logfile", "-", "app:app"]
