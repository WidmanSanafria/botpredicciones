# Checkpoint #001 — Inicio del Proyecto botPredicciones

## Metadata
- **Fecha**: 2026-06-18
- **Versión checkpoint**: #001
- **Estado**: Fundación — stack y arquitectura por definir

---

## ¿Qué estamos construyendo?

Bot de predicciones deportivas que:
- Obtiene datos en tiempo real y diariamente (APIs + scraping)
- Genera predicciones basadas en datos históricos y actuales
- Envía notificaciones via Telegram con picks/recomendaciones

---

## Decisión de Stack Técnico (propuesta)

| Capa | Tecnología | Justificación |
|------|-----------|---------------|
| Lenguaje | **Python** | Ecosistema robusto para: web scraping (Scrapy/Playwright), APIs (FastAPI), ML ligero (scikit-learn), y bot Telegram (python-telegram-bot) |
| Scraping | Playwright / BeautifulSoup | Playwright para JS-rendered sites, BS4 para HTML estático |
| API deportiva | API-FOOTBALL (o similar) | Datos estructurados, límites gratuitos generosos |
| Bot Telegram | python-telegram-bot | Webhook o polling, manejo de comandos, inline keyboards |
| Scheduler | APScheduler | Tareas diarias (obtener fixtures, enviar picks del día) |
| Persistencia | SQLite (MVP) → PostgreSQL | Ligero para empezar, migra cuando crezca |
| Despliegue | Local → Docker → VPS | Iterativo, sin over-engineering |

[Probable] Python es la elección correcta aquí porque el ecosistema de scraping + bots + scheduling es maduro y no requiere context switching de lenguajes.

---

## Arquitectura Tentativa (MVP)

```
┌─────────────────┐
│   Telegram Bot  │ ← Interfaz usuario (comandos, notificaciones)
└────────┬────────┘
         │
┌────────▼────────┐
│  Orchestrator   │ ← APScheduler (tareas + triggers)
│  (Python main)  │
└────────┬────────┘
         │
    ┌────┴────┐
    ▼         ▼
┌────────┐ ┌────────┐
│ Scrapers │ │  APIs  │ ← Fuente de datos
│(Selenium)│ │(Requests)│
└────┬────┘ └────┬────┘
     └─────────────┘
              ▼
        ┌──────────┐
        │  Parser/ │ ← Limpieza y normalización
        │ Cleaner  │
        └────┬─────┘
             ▼
        ┌──────────┐
        │ Predictor│ ← Lógica de predicción (estadística/ML básico)
        │ Engine   │
        └────┬─────┘
             ▼
        ┌──────────┐
        │  SQLite  │ ← Almacenamiento historial + resultados
        └──────────┘
```

---

## Temas Abiertos / Pendientes

1. [ ] **Deporte específico**: ¿Fútbol (liga / Champions)? ¿Todos?
2. [ ] **Tipo de mercado**: 1X2, over/under, ambos anotan, hándicap asiático
3. [ ] **Modelo de predicción**: ¿Solo estadística básica o ML?
4. [ ] **Proveedor de odds**: ¿Necesitamos odds para comparar valor?
5. [ ] **Gestión de bankroll**: ¿El bot solo notifica o también sugiere stakes?
6. [ ] **Entorno de desarrollo**: ¿Tu Mac o container desde el inicio?

---

## Reglas Activas del Proyecto

> **Reglas de interacción (permanentes):**
> 1. No acordar por default — desafiar primero
> 2. Calificar confianza: [Seguro] / [Probable] / [Adivinando]
> 3. Prohibido: "Buena pregunta", "Tienes toda la razón", "Totalmente", etc.
> 4. Discrepar con estructura: "No estoy de acuerdo porque X. Haría Y. Riesgo: Z"
> 5. Verdad incómoda primero, primera línea
> 6. Sin introducciones vacías — ir directo a lo útil
> 7. Mantener postura si hay contradicción sin nueva info
> 8. Integración interactiva paso a paso: qué, cómo, por qué, objetivo
> 9. Explicaciones para TDAH: paso a paso, sencillo, ejemplos cotidianos

