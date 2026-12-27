#!/usr/bin/env bash
set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ENV_FILE="$PROJECT_ROOT/.env"
COMPOSE_FILE="$PROJECT_ROOT/docker/docker-compose.yml"
COMPOSE=(docker compose -p stockpilot-dev --env-file "$ENV_FILE" -f "$COMPOSE_FILE")

if [ ! -f "$ENV_FILE" ]; then
  echo "Le fichier .env est absent. Exécutez d'abord ./scripts/setup.sh." >&2
  exit 1
fi

"${COMPOSE[@]}" up -d
"${COMPOSE[@]}" exec bench bash -lc 'cd .devbench && bench start'
