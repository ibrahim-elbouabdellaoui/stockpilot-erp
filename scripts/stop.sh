#!/usr/bin/env bash
set -euo pipefail
PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
FRAPPE_ROOT="$PROJECT_ROOT/.local/frappe_docker"
DOCKER_ROOT="$PROJECT_ROOT/docker"
cd "$FRAPPE_ROOT"
COMPOSE_ARGS=(-f compose.yaml)
for override in overrides/compose.mariadb.yaml overrides/compose.redis.yaml; do
  [ -f "$override" ] && COMPOSE_ARGS+=(-f "$override")
done
COMPOSE_ARGS+=(-f "$DOCKER_ROOT/docker-compose.yml")
docker compose "${COMPOSE_ARGS[@]}" down
