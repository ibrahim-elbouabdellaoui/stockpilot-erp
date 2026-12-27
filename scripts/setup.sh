#!/usr/bin/env bash
set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
FRAPPE_ROOT="$PROJECT_ROOT/.local/frappe_docker"
DOCKER_ROOT="$PROJECT_ROOT/docker"

for command_name in git docker; do
  if ! command -v "$command_name" >/dev/null 2>&1; then
    echo "Commande obligatoire introuvable : $command_name" >&2
    exit 1
  fi
done

docker version >/dev/null
docker compose version >/dev/null

mkdir -p "$PROJECT_ROOT/.local"
if [ ! -d "$FRAPPE_ROOT/.git" ]; then
  rm -rf "$FRAPPE_ROOT"
  git clone https://github.com/frappe/frappe_docker.git "$FRAPPE_ROOT"
fi

if [ -z "${DB_ROOT_PASSWORD:-}" ]; then
  read -rsp "Mot de passe root MariaDB : " DB_ROOT_PASSWORD
  echo
fi
if [ -z "${ADMIN_PASSWORD:-}" ]; then
  read -rsp "Mot de passe administrateur ERPNext : " ADMIN_PASSWORD
  echo
fi
export DB_ROOT_PASSWORD ADMIN_PASSWORD

cd "$FRAPPE_ROOT"
if [ ! -f .env ] && [ -f example.env ]; then
  cp example.env .env
fi
export DB_PASSWORD="$DB_ROOT_PASSWORD"

echo "Construction de l'image StockPilot..."
docker build -f "$DOCKER_ROOT/Dockerfile" -t stockpilot-erpnext:v16.64.1 "$PROJECT_ROOT/stockpilot"

COMPOSE_ARGS=(-f compose.yaml)
for override in overrides/compose.mariadb.yaml overrides/compose.redis.yaml; do
  if [ -f "$override" ]; then
    COMPOSE_ARGS+=(-f "$override")
  fi
done
COMPOSE_ARGS+=(-f "$DOCKER_ROOT/docker-compose.yml")

echo "Demarrage des conteneurs..."
docker compose "${COMPOSE_ARGS[@]}" up -d

if ! docker compose "${COMPOSE_ARGS[@]}" exec -T db mariadb --user=root "--password=$DB_ROOT_PASSWORD" --execute "SELECT 1" >/dev/null 2>&1; then
  echo "Mot de passe MariaDB refuse. Pour un volume deja initialise, utilisez le mot de passe DB_PASSWORD present dans .local/frappe_docker/.env. Changer DB_PASSWORD ne modifie pas le mot de passe d'un volume existant." >&2
  exit 1
fi

if ! docker compose "${COMPOSE_ARGS[@]}" exec -T backend test -f sites/stockpilot.localhost/site_config.json; then
  echo "Creation du site stockpilot.localhost..."
  docker compose "${COMPOSE_ARGS[@]}" exec -T backend bench new-site stockpilot.localhost \
    --db-root-password "$DB_ROOT_PASSWORD" \
    --admin-password "$ADMIN_PASSWORD"
fi

docker compose "${COMPOSE_ARGS[@]}" exec -T redis-cache redis-cli DEL 'None|app_modules' >/dev/null

if ! installed_apps=$(docker compose "${COMPOSE_ARGS[@]}" exec -T backend bench --site stockpilot.localhost list-apps); then
  echo "Le site existe mais sa base est inaccessible ou incomplete. Aucune donnee n'a ete supprimee. Verifiez le site avant de le recreer." >&2
  exit 1
fi

if ! grep -qx "erpnext" <<< "$installed_apps"; then
  echo "Installation d'ERPNext..."
  docker compose "${COMPOSE_ARGS[@]}" exec -T backend bench --site stockpilot.localhost install-app erpnext
  installed_apps+=$'\nerpnext'
fi

if ! grep -qx "stockpilot" <<< "$installed_apps"; then
  echo "Installation de l'application StockPilot..."
  docker compose "${COMPOSE_ARGS[@]}" exec -T backend bench --site stockpilot.localhost install-app stockpilot
fi

docker compose "${COMPOSE_ARGS[@]}" exec -T backend bench --site stockpilot.localhost migrate
docker compose "${COMPOSE_ARGS[@]}" exec -T backend bench build --app stockpilot

echo
echo "StockPilot est disponible sur http://localhost:8080"
echo "Utilisateur : Administrator"
