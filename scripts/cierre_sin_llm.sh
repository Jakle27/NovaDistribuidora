#!/usr/bin/env bash
# Ejecutar: bash scripts/cierre_sin_llm.sh
set -euo pipefail
cd "$(dirname "$0")/.."
docker compose config --quiet
docker compose build api
docker compose run --rm --no-deps \
  -e MLFLOW_TRACKING_URI= \
  -v "$PWD/tests:/app/tests:ro" \
  -v "$PWD/requirements-dev.txt:/app/requirements-dev.txt:ro" \
  api sh -c 'python -m pip install -q -r requirements-dev.txt && python -m unittest discover -s tests -v' \
  2>&1 | tee evidencia/pruebas_actualizacion_final.txt
docker compose up -d api mlflow
printf '\nComparación de planes históricos: NO se llama a OpenRouter.\n'
set +e
timeout 240s docker compose run --rm --no-deps \
  -e MLFLOW_HTTP_REQUEST_TIMEOUT=3 \
  -e MLFLOW_HTTP_REQUEST_MAX_RETRIES=0 \
  -v "$PWD/evidencia:/app/evidencia" \
  api python -u -m scripts.comparar_trazas \
  2>&1 | tee evidencia/ejecucion_comparacion_replay.txt
codigo=${PIPESTATUS[0]}
set -e
if [ "$codigo" != 0 ]; then
  printf '\nLa comparación no terminó (código %s). Se conservan caché y registros.\n' "$codigo"
fi
printf '\nPruebas finalizadas. Revisar evidencia/comparacion_arquitecturas.json si existe.\n'
printf 'No se realizaron llamadas nuevas a OpenRouter.\n'
