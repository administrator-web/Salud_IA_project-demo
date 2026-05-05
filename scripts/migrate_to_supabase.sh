#!/usr/bin/env bash
set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PYTHON_BIN="$PROJECT_ROOT/.venv/bin/python"

if [[ ! -x "$PYTHON_BIN" ]]; then
  echo "No se encontró el entorno virtual en $PYTHON_BIN"
  echo "Crea el venv en .venv e instala dependencias antes de migrar."
  exit 1
fi

if [[ -z "${DATABASE_URL:-}" ]]; then
  echo "Falta DATABASE_URL en el entorno."
  echo "Ejemplo: export DATABASE_URL='postgresql://user:pass@host:5432/dbname?sslmode=require'"
  exit 1
fi

DATA_DIR="$PROJECT_ROOT/data"
DUMP_FILE="$DATA_DIR/salud_ia_dump.json"

mkdir -p "$DATA_DIR"

cd "$PROJECT_ROOT"

"$PYTHON_BIN" manage.py dumpdata \
  --natural-foreign \
  --natural-primary \
  --exclude contenttypes \
  --exclude auth.Permission \
  --exclude admin.LogEntry \
  --indent 2 \
  > "$DUMP_FILE"

echo "Dump generado en $DUMP_FILE"

"$PYTHON_BIN" manage.py migrate --noinput

"$PYTHON_BIN" manage.py loaddata "$DUMP_FILE"

echo "Migración a Supabase completada."
