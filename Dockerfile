# Web + panel + agentes de Antonela · Bienestar y belleza (IT-10).
# Pensado para EasyPanel en un VPS de Hostinger (Día 18 del curso).
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    APP_HOST=0.0.0.0 \
    APP_PORT=8000 \
    APP_ENV=production

WORKDIR /app
COPY backend/requirements.txt backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt

COPY backend/app backend/app
COPY config config
COPY skills skills
COPY frontend/web frontend/web
COPY frontend/panel frontend/panel

# Corre sin permisos de administrador. La base vive en /app/data (volumen: no se pierde al actualizar).
RUN useradd --create-home --uid 1000 antonela \
    && mkdir -p /app/data && chown -R antonela /app/data
USER antonela
WORKDIR /app/backend

EXPOSE 8000
HEALTHCHECK --interval=60s --timeout=5s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/robots.txt', timeout=4)"

CMD ["python", "-m", "app.servidor"]
