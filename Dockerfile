# ── Stage 1: build dependencies ───────────────────────────────────────────────
FROM python:3.11-slim AS builder

WORKDIR /build

COPY app/requirements.txt .

RUN pip install --upgrade pip --no-cache-dir \
 && pip install --no-cache-dir --prefix=/install -r requirements.txt


# ── Stage 2: runtime ──────────────────────────────────────────────────────────
FROM python:3.11-slim

LABEL maintainer="AltDel" \
      version="1.0" \
      description="A4 Cipher — Flask"

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app

RUN groupadd --system --gid 1001 a4cipher \
 && useradd  --system --uid 1001 --gid a4cipher \
             --no-create-home --shell /sbin/nologin a4cipher

COPY --from=builder /install /usr/local

WORKDIR /app

COPY app/app.py      ./app.py
COPY app/cipher.py   ./cipher.py
COPY app/templates/  ./templates/

RUN chown -R a4cipher:a4cipher /app \
 && find /app -type d -exec chmod 755 {} \; \
 && find /app -type f -exec chmod 644 {} \;

USER a4cipher

EXPOSE 8080

CMD ["gunicorn", "app:app", \
     "--bind", "0.0.0.0:8080", \
     "--workers", "2"]
