# botPredicciones — Memoria del Proyecto

## Metadata
- **Proyecto**: Bot de Predicciones Deportivas
- **Ubicación**: `/Users/wsanafria/widman/openclawKimi/botPredicciones/`
- **Inicio**: 2026-06-18
- **Última actualización**: 2026-06-19
- **Estado**: En desarrollo — MVP en construcción

---

## ¿Qué estamos construyendo?

Bot de predicciones deportivas que:
- Obtiene datos en tiempo real y diariamente (APIs + scraping)
- Genera predicciones basadas en datos históricos y actuales
- Envía notificaciones via Telegram con picks/recomendaciones

---

## Stack Técnico Definido

| Capa | Tecnología | Estado |
|------|-----------|--------|
| Lenguaje | Python 3.14 | ✅ Activo |
| Base de datos | PostgreSQL 16 (Docker) | ✅ Configurado |
| ORM | SQLAlchemy 2.0 + asyncpg | ✅ Implementado |
| Scheduler | APScheduler | ✅ En requirements |
| Bot Telegram | python-telegram-bot v20+ | ✅ En requirements |
| Math/Stats | NumPy, Pandas, SciPy | ✅ En requirements |
| Config | Pydantic + pydantic-settings | ✅ En requirements |
| Logging | structlog | ✅ En requirements |
| Testing | pytest + pytest-asyncio | ✅ En requirements |

---

## Estructura del Proyecto

```
botPredicciones/
├── memory/              # Memoria del proyecto (este sistema)
├── src/
│   ├── config.py        # Configuración centralizada
│   ├── database/        # Capa de persistencia
│   │   ├── __init__.py
│   │   ├── models.py    # Modelos SQLAlchemy
│   │   └── session.py   # Gestión de sesiones DB
│   └── models/          # Modelos de datos/negocio
│       ├── __init__.py
│       ├── base.py      # Clases base
│       ├── match_data.py # Datos de partidos
│       └── poisson.py   # Modelo probabilístico Poisson
├── data/                # Datos locales/brutos
├── notebooks/           # Jupyter notebooks para análisis
├── tests/               # Tests unitarios
├── docker-compose.yml   # PostgreSQL local
├── requirements.txt     # Dependencias Python
├── start.sh            # Script de inicio
└── .env.example        # Variables de entorno ejemplo
```

---

## Decisiones Tomadas

### Database
- PostgreSQL 16 via Docker Compose (puerto 5434 → 5432)
- Usuario: `botapuestas`
- DB: `bot_predicciones`
- SQLAlchemy 2.0 con asyncpg para operaciones async

### Modelo de Predicción (Inicial)
- Distribución de Poisson como baseline para predicción de goles
- Extensible a modelos más complejos posteriormente

---

## Temas Abiertos / Pendientes

1. [ ] **Deporte específico**: ¿Fútbol (liga / Champions)? ¿Todos?
2. [ ] **Tipo de mercado**: 1X2, over/under, ambos anotan, hándicap asiático
3. [ ] **Modelo de predicción**: ¿Solo estadística básica o ML?
4. [ ] **Proveedor de odds**: ¿Necesitamos odds para comparar valor?
5. [ ] **Gestión de bankroll**: ¿El bot solo notifica o también sugiere stakes?
6. [ ] **Bot Telegram**: Implementar handlers y comandos
7. [ ] **Scraping/API**: Integrar API-FOOTBALL o similar
8. [ ] **Scheduler**: Configurar tareas automáticas (diarias, pre-partido)
9. [ ] **Tests**: Escribir tests para modelos actuales
10. [ ] **Docker**: Añadir Dockerfile para el bot

---

## Reglas Activas del Proyecto

> 1. No acordar por default — desafiar primero
> 2. Calificar confianza: [Seguro] / [Probable] / [Adivinando]
> 3. Prohibido: "Buena pregunta", "Tienes toda la razón", "Totalmente", etc.
> 4. Discrepar con estructura: "No estoy de acuerdo porque X. Haría Y. Riesgo: Z"
> 5. Verdad incómoda primero, primera línea
> 6. Sin introducciones vacías — ir directo a lo útil
> 7. Mantener postura si hay contradicción sin nueva info
> 8. Integración interactiva paso a paso: qué, cómo, por qué, objetivo
> 9. Explicaciones para TDAH: paso a paso, sencillo, ejemplos cotidianos
