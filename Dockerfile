# Analyse Produit — Django PDF bulletin generator
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    # Production defaults (override with .env.docker / docker compose)
    DEBUG=False \
    ALLOWED_HOSTS=localhost,127.0.0.1 \
    PUBLIC_BASE_URL=http://localhost:8000 \
    SQLITE_PATH=/app/data/db.sqlite3 \
    MEDIA_ROOT=/app/media \
    SERVE_MEDIA=True \
    GUNICORN_WORKERS=3

WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

# Static files are collected at build time and served by WhiteNoise.
RUN SECRET_KEY=build-only python manage.py collectstatic --noinput \
    && useradd --create-home --uid 1000 app \
    && mkdir -p /app/data /app/media \
    && chown -R app:app /app/data /app/media \
    && chmod +x /app/docker/entrypoint.sh

USER app

VOLUME ["/app/data", "/app/media"]
EXPOSE 8000

ENTRYPOINT ["/app/docker/entrypoint.sh"]
CMD ["sh", "-c", "gunicorn config.wsgi:application --bind 0.0.0.0:8000 --workers ${GUNICORN_WORKERS} --access-logfile -"]
