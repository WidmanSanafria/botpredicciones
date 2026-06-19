# 🚀 Despliegue en Render.com - botPredicciones

Este documento describe cómo desplegar el bot en **Render.com** para que corra 24/7 en la nube.

## ⚠️ Limitación Importante de Render Free Tier

Render **free tier** duerme el servicio después de **15 minutos de inactividad** (sin requests HTTP entrantes). El bot usa **webhooks** para evitar esto: Telegram envía un POST a tu URL cada vez que alguien interactúa con el bot, lo que mantiene el servicio activo.

**Pero**: si nadie interactúa por >15 min, el servicio se duerme y el primer mensaje tardará 30-50 segundos (cold start).

**Solución**: Usa un servicio de ping gratuito (ej. [UptimeRobot](https://uptimerobot.com)) para hacer ping a tu URL cada 10 minutos.

---

## 📋 Pasos para Desplegar

### 1. Preparar el Código (GitHub)

```bash
# En tu computador local, dentro del proyecto:
git init
git add .
git commit -m "Ready for Render deployment"

# Crea un repositorio en GitHub y sube el código:
git remote add origin https://github.com/TU_USUARIO/botpredicciones.git
git branch -M main
git push -u origin main
```

### 2. Crear Web Service en Render

1. Entra a [render.com](https://render.com) e inicia sesión
2. Click en **"New +"** → **"Web Service"**
3. Conecta tu repositorio de GitHub
4. Configura:
   - **Name**: `botpredicciones`
   - **Runtime**: `Docker`
   - **Branch**: `main`

5. Click en **"Create Web Service"**

### 3. Configurar Variables de Entorno

En el dashboard de Render, ve a tu servicio → **Environment** y agrega:

```env
TELEGRAM_BOT_TOKEN=831017xxxxxxxx:xxxxxxxxxxxxxxxx-xxxxxxxxfgxI
TELEGRAM_ADMIN_ID=5517617300
TELEGRAM_INFO_CHANNEL_ID=5517617300
API_SPORTS_KEY=25fba6xxxxxxxxxxxxxxx:e0d2
BOT_MODE=webhook
PORT=8000
WEBHOOK_URL=https://botpredicciones.onrender.com
```

> **IMPORTANTE**: Actualiza `WEBHOOK_URL` según la URL real que Render te asigne (verás la URL en el dashboard).

### 4. Variables Opcionales

```env
DEFAULT_CONFIDENCE_THRESHOLD=55.0
TIMEZONE=America/Guayaquil
NIGITLY_BATCH_HOUR=10
NIGITLY_BATCH_MINUTE=30
```

### 5. Deploy Automático

Render detectará el `Dockerfile` y `render.yaml` automáticamente. El despliegue es automático en cada `git push` a `main`.

### 6. Configurar UptimeRobot (Recomendado)

Para evitar que el servicio se duerma:

1. Crea una cuenta gratuita en [uptimerobot.com](https://uptimerobot.com)
2. Añade un nuevo monitor:
   - **Monitor Type**: HTTP(s)
   - **Friendly Name**: `botpredicciones`
   - **URL**: `https://botpredicciones.onrender.com`
   - **Monitoring Interval**: 5 minutos

---

## 🔒 Seguridad

- **NUNCA commitees `.env` o `start.sh`** al repositorio (ya están en `.gitignore`)
- Las credenciales sensibles van solo en las variables de entorno de Render
- `.dockerignore` evita que archivos sensibles se copien a la imagen Docker

---

## 🧪 Verificar que Funcione

1. Abre Telegram y envía `/start` a tu bot
2. El bot debería responder al instante (si está activo) o en ~30 segundos (si estaba dormido)
3. Revisa los logs en el dashboard de Render para verificar que no hay errores

---

## 📊 Monitoreo

En el dashboard de Render, puedes ver:
- **Logs**: Actividad del bot en tiempo real
- **Metrics**: Uso de CPU y memoria
- **Events**: Despliegues y reinicios

---

## 🛠 Troubleshooting

### "Service not found"
- Verifica que el nombre del servicio en `render.yaml` coincida
- Asegúrate de que el repositorio esté conectado correctamente

### "Webhook not responding"
- Verifica que `WEBHOOK_URL` esté configurada correctamente
- Revisa los logs de Render para ver errores de conexión

### "Rate limit exceeded"
- El bot limita a 50 requests/día (la mitad del free tier de API-FOOTBALL)
- Espera hasta mañana o verifica que la caché esté funcionando

---

## 💰 Costo

| Componente | Costo | Límites |
|---|---|---|
| **Web Service (Free)** | $0/mes | Se duerme tras 15 min de inactividad |
| **Background Worker** | $0/mes | No se duerme, pero más caro que Free |
| **PostgreSQL (Free)** | $0/mes | 1GB, se elimina tras 90 días |

Para 24/7 sin cold starts, considera **Render Starter** (~$7/mes) o el workaround con UptimeRobot (gratis).
