# Salud IA

Plataforma web orientada a salud comunitaria con chatbot, ferias de salud, campañas y panel personal de métricas.

## Funcionalidades principales
- Chatbot con contexto de perfil del paciente.
- Registro y perfil clínico con foto.
- Panel de salud con métricas, laboratorio y gamificación.
- Publicación de ferias con imágenes, edición/eliminación por propietario.
- Galería visual de actividades.

## Requisitos
- Python 3.10+
- Node.js (opcional, para tareas frontend)
- Docker y Docker Compose (para entorno contenedorizado)

## Ejecución local sin Docker
```bash
python -m venv venv
# Windows PowerShell
.\venv\Scripts\Activate.ps1

pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

Abrir: http://127.0.0.1:8000

## Ejecución con Docker (local)
Archivos usados:
- [Dockerfile](Dockerfile)
- [docker-compose.yml](docker-compose.yml)
- [.dockerignore](.dockerignore)

Comandos:
```bash
docker compose up --build
```

Aplicación: http://localhost:8000

Servicios de Compose:
- web: Django + Gunicorn (contenedor)
- db: PostgreSQL 15 (contenedor)

## Deploy en Render (Blueprint)
Archivo usado:
- [render.yaml](render.yaml)

Render detectará automáticamente:
- 1 web service en Docker
- 1 base de datos PostgreSQL

### Variables de entorno requeridas
- SECRET_KEY
- DEBUG=False
- DATABASE_URL (inyectada por Render al vincular la DB)
- ALLOWED_HOSTS (.onrender.com)
- CSRF_TRUSTED_ORIGINS (https://tu-servicio.onrender.com)
- GROQ_API_KEY (si usarás el chatbot IA)

## Start Command en Render
Como el servicio es Docker, el arranque real viene del [Dockerfile](Dockerfile) con Gunicorn:

```bash
gunicorn saludia.wsgi:application --bind 0.0.0.0:8000 --workers 3
```

## Notas de configuración
- No se modificó la lógica interna de archivos .py para Dockerizar.
- Si en tu entorno faltara conexión dinámica a DB, valida que DATABASE_URL esté definida en Render.

## Dependencias relevantes para deploy
Incluidas en [requirements.txt](requirements.txt):
- gunicorn
- psycopg2-binary
- whitenoise
- dj-database-url
