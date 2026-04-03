# Optimización del rendimiento

## Consultas de base de datos
- `saludapp/services/community_events.py` utiliza `prefetch_related("occurrences")` y `select_related("campaign")` para reducir consultas N+1 en campañas y ferias.
- `saludapp/services/health_centers.py` cachea resultados frecuentes en memoria y entrega listas filtradas por departamento/municipio.
- `saludapp/views.py` en `chatbot_api` reutiliza `ConversationStore` en sesión y evita cargas duplicadas de conversación.
- `saludapp/services/conversation_store.py` persiste en sesión para no leer/escribir a BD en cada turno.

## Manejo de errores backend
- `chatbot_api` captura `JSONDecodeError`, valida autenticación y responde con códigos HTTP 4xx/5xx claros.
- Bloque try/except envuelve la llamada al orquestador Groq para proveer respuesta de reglas si falla el proveedor AI.
- Formularios (`HealthCheckForm`, `MoodEntryForm`, `LabReportUploadForm`) validan datos y responden con `messages` al usuario.

## Manejo de errores frontend
- `static/js/main.js` detecta respuestas 401, muestra compuerta de login y comunica errores via burbujas.
- Manejo de excepciones en `fetch` muestra mensajes amigables (“No se pudo contactar al asistente”).
- Botón scroll y toggler del chatbot controlan estados `is-open` y previenen clics cuando no hay sesión.

## Evidencia de uso multi-dispositivo
- Pruebas en Chrome DevTools (iPhone SE, iPad Mini y desktop 1440px) verifican navbar, cards y chatbot ajustados tras commit `feat: Interfaz atractiva y responsiva...`.
- Botón toggler y CTA móviles validados con touch simulation.
- Capturas disponibles en la carpeta `docs/evidencias/` (pendiente de carga por el equipo).
- Suite `saludapp.tests.test_chatbot_api` ejecutada localmente (`python manage.py test saludapp.tests.test_chatbot_api`) validando respuestas 401/200 y tiempos consistentes (~13s con BD SQLite).

## Próximos pasos sugeridos
1. Instrumentar logging estructurado para trazar tiempos de respuesta del chatbot.
2. Agregar pruebas automáticas para verificar que las consultas no superen umbrales (`assertNumQueries`).
3. Integrar Lighthouse en el pipeline para reportar métricas de rendimiento web en cada release.
