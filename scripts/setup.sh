#!/usr/bin/env bash
set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ENV_FILE="$PROJECT_ROOT/.env"
ENV_EXAMPLE="$PROJECT_ROOT/docker/.env.example"
COMPOSE_FILE="$PROJECT_ROOT/docker/docker-compose.yml"
COMPOSE=(docker compose -p stockpilot-dev --env-file "$ENV_FILE" -f "$COMPOSE_FILE")

for command_name in docker; do
  if ! command -v "$command_name" >/dev/null 2>&1; then
    echo "Commande obligatoire introuvable : $command_name" >&2
    exit 1
  fi
done
docker version >/dev/null
docker compose version >/dev/null

if [ ! -f "$ENV_FILE" ]; then
  cp "$ENV_EXAMPLE" "$ENV_FILE"
  echo "Le fichier .env a été créé. Définissez ses mots de passe, puis relancez le script." >&2
  exit 1
fi
if grep -q 'replace-with-a-long-random-password' "$ENV_FILE"; then
  echo "Remplacez les mots de passe d'exemple dans .env avant de continuer." >&2
  exit 1
fi

"${COMPOSE[@]}" up -d

run_bench() {
  "${COMPOSE[@]}" exec -T bench bash -lc "$1"
}

run_bench 'if [ ! -d .devbench ]; then bench init --python python3.12 --skip-redis-config-generation --frappe-branch version-15 .devbench; fi'
run_bench 'cd .devbench && bench set-config -g db_host mariadb'
run_bench 'cd .devbench && bench set-config -g db_port 3306'
run_bench 'cd .devbench && bench set-config -g redis_cache redis://redis-cache:6379'
run_bench 'cd .devbench && bench set-config -g redis_queue redis://redis-queue:6379'
run_bench 'cd .devbench && bench set-config -g redis_socketio redis://redis-queue:6379'
run_bench 'cd .devbench && if [ ! -d apps/erpnext ]; then bench get-app --branch version-15 erpnext https://github.com/frappe/erpnext; fi'
run_bench 'cd .devbench && if [ ! -d apps/stockpilot ]; then bench get-app --branch main stockpilot https://github.com/ibrahim-elbouabdellaoui/stockpilot-erp; fi'
run_bench 'cd .devbench && if [ ! -f sites/stockpilot.localhost/site_config.json ]; then bench new-site stockpilot.localhost --mariadb-user-host-login-scope=% --db-root-password="$MARIADB_ROOT_PASSWORD" --admin-password="$STOCKPILOT_ADMIN_PASSWORD" --install-app erpnext; fi'

installed_apps="$(run_bench 'cd .devbench && bench --site stockpilot.localhost list-apps')"
if ! grep -qx 'erpnext' <<< "$installed_apps"; then
  run_bench 'cd .devbench && bench --site stockpilot.localhost install-app erpnext'
fi
if ! grep -qx 'stockpilot' <<< "$installed_apps"; then
  run_bench 'cd .devbench && bench --site stockpilot.localhost install-app stockpilot'
fi

run_bench 'cd .devbench && bench --site stockpilot.localhost set-config developer_mode 1'
run_bench 'cd .devbench && bench --site stockpilot.localhost migrate'
run_bench 'cd .devbench && bench build --app stockpilot'

echo
echo "Installation terminée. Lancez ./scripts/start.sh pour démarrer StockPilot."
echo "URL : http://stockpilot.localhost:8000"
