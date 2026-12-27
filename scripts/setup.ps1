$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $PSScriptRoot
$EnvFile = Join-Path $ProjectRoot ".env"
$EnvExample = Join-Path $ProjectRoot "docker\.env.example"
$ComposeFile = Join-Path $ProjectRoot "docker\docker-compose.yml"
$ComposeArgs = @("-p", "stockpilot-dev", "--env-file", $EnvFile, "-f", $ComposeFile)

function Assert-Command([string]$Name) {
    if (-not (Get-Command $Name -ErrorAction SilentlyContinue)) {
        throw "Commande obligatoire introuvable : $Name"
    }
}

function Invoke-Bench([string]$Command) {
    & docker compose @ComposeArgs exec -T bench bash -lc $Command
    if ($LASTEXITCODE -ne 0) {
        throw "Échec de la commande exécutée dans le conteneur bench."
    }
}

Assert-Command "docker"
docker version *> $null
if ($LASTEXITCODE -ne 0) {
    throw "Docker n'est pas accessible. Démarrez Docker Desktop et relancez le script."
}
docker compose version *> $null
if ($LASTEXITCODE -ne 0) {
    throw "Docker Compose v2 est requis."
}

if (-not (Test-Path $EnvFile)) {
    Copy-Item $EnvExample $EnvFile
    throw "Le fichier .env a été créé. Définissez ses mots de passe, puis relancez le script."
}

$Environment = Get-Content $EnvFile -Raw
if ($Environment -match "replace-with-a-long-random-password") {
    throw "Remplacez les mots de passe d'exemple dans .env avant de continuer."
}

& docker compose @ComposeArgs up -d
if ($LASTEXITCODE -ne 0) {
    throw "Le démarrage des services Docker a échoué."
}

Invoke-Bench 'if [ ! -d .devbench ]; then bench init --python python3.12 --skip-redis-config-generation --frappe-branch version-15 .devbench; fi'
Invoke-Bench 'cd .devbench && bench set-config -g db_host mariadb'
Invoke-Bench 'cd .devbench && bench set-config -g db_port 3306'
Invoke-Bench 'cd .devbench && bench set-config -g redis_cache redis://redis-cache:6379'
Invoke-Bench 'cd .devbench && bench set-config -g redis_queue redis://redis-queue:6379'
Invoke-Bench 'cd .devbench && bench set-config -g redis_socketio redis://redis-queue:6379'
Invoke-Bench 'cd .devbench && if [ ! -d apps/erpnext ]; then bench get-app --branch version-15 erpnext https://github.com/frappe/erpnext; fi'
Invoke-Bench 'cd .devbench && if [ ! -d apps/stockpilot ]; then bench get-app --branch main stockpilot https://github.com/ibrahim-elbouabdellaoui/stockpilot-erp; fi'
Invoke-Bench 'cd .devbench && if [ ! -f sites/stockpilot.localhost/site_config.json ]; then bench new-site stockpilot.localhost --mariadb-user-host-login-scope=% --db-root-password="$MARIADB_ROOT_PASSWORD" --admin-password="$STOCKPILOT_ADMIN_PASSWORD" --install-app erpnext; fi'

$InstalledApps = & docker compose @ComposeArgs exec -T bench bash -lc 'cd .devbench && bench --site stockpilot.localhost list-apps'
if ($LASTEXITCODE -ne 0) {
    throw "Impossible de lire les applications du site. Vérifiez les journaux et la configuration MariaDB."
}
if (($InstalledApps -join "`n") -notmatch "(?m)^erpnext\s*$") {
    Invoke-Bench 'cd .devbench && bench --site stockpilot.localhost install-app erpnext'
}
if (($InstalledApps -join "`n") -notmatch "(?m)^stockpilot\s*$") {
    Invoke-Bench 'cd .devbench && bench --site stockpilot.localhost install-app stockpilot'
}

Invoke-Bench 'cd .devbench && bench --site stockpilot.localhost set-config developer_mode 1'
Invoke-Bench 'cd .devbench && bench --site stockpilot.localhost migrate'
Invoke-Bench 'cd .devbench && bench build --app stockpilot'

Write-Host ""
Write-Host "Installation terminée. Lancez .\scripts\start.ps1 pour démarrer StockPilot."
Write-Host "URL : http://stockpilot.localhost:8000"
