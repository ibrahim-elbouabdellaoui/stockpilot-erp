$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $PSScriptRoot
$EnvFile = Join-Path $ProjectRoot ".env"
$ComposeFile = Join-Path $ProjectRoot "docker\docker-compose.yml"
$ComposeArgs = @("-p", "stockpilot-dev", "--env-file", $EnvFile, "-f", $ComposeFile)

if (-not (Test-Path $EnvFile)) {
    throw "Le fichier .env est absent. Exécutez d'abord .\scripts\setup.ps1."
}

& docker compose @ComposeArgs up -d
if ($LASTEXITCODE -ne 0) {
    throw "Le démarrage des services Docker a échoué."
}

& docker compose @ComposeArgs exec bench bash -lc 'cd .devbench && bench start'
if ($LASTEXITCODE -ne 0) {
    throw "Le serveur Frappe s'est arrêté avec une erreur."
}
