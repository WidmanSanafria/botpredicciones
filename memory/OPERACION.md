# Manual de Operación — botPredicciones

## Iniciar el Bot

```bash
cd /Users/wsanafria/widman/openclawKimi/botPredicciones

# Variables de entorno
export $(cat .env | xargs)

# Modo desarrollo (polling)
venv/bin/python -m src.main

# Modo producción (Docker + PostgreSQL)
docker-compose up --build -d
```

## Comandos del Bot (Telegram)

| Comando | Descripción |
|---------|-------------|
| `/start` | Inicio e instrucciones |
| `/help` | Guía completa |
| `/predict <local> <visitante>` | Predicción con datos reales |
| `/stats` | Estadísticas del modelo |

## Apagar el Bot

```bash
# Si está en foreground: Ctrl+C

# Si está en background:
ps aux | grep "src.main" | awk '{print $2}' | xargs kill -9

# Docker:
docker-compose down
```

## Límites de API (Free Tier)

- **API-FOOTBALL**: 100 requests/día
- **Cache**: 6 horas de TTL
- **Recomendado**: No hacer más de 2-3 predicciones/día en pruebas

## Troubleshooting

### "Conflict: terminated by other getUpdates request"
Hay otra instancia del bot corriendo. Mata todos los procesos anteriores antes de iniciar.

### "No se encontró fixture"
La API no tiene partido próximo con esos nombres exactos. Prueba con nombres oficiales o IDs de equipo.

### Token inválido
Verifica que `.env` tenga `TELEGRAM_BOT_TOKEN` correcto.
