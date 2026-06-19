# Dockerfile para botPredicciones - Optimizado para Render.com
# Usa variables de entorno (no incluye .env en la imagen)

FROM python:3.11-slim-bookworm

WORKDIR /app

# Instalar dependencias del sistema
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Crear usuario no-root para seguridad
RUN useradd -m -s /bin/bash appuser

# Copiar e instalar dependencias
COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

# Copiar código fuente (excluye .env y start.sh gracias a .dockerignore)
COPY src/ /app/src/

# Crear directorios para datos persistentes
RUN mkdir -p /app/data/cache && chown -R appuser:appuser /app

# Cambiar a usuario no-root
USER appuser

# Puerto para webhooks (Render asigna PORT automáticamente)
EXPOSE 8000

# Comando: ejecutar el bot
CMD ["python", "-m", "src.main"]
