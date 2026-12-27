$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $PSScriptRoot
$EnvFile = Join-Path $ProjectRoot ".env"
$ComposeFile = Join-Path $ProjectRoot "docker\docker-compose.yml"
$ComposeArgs = @("-p", "stockpilot-dev", "--env-file", $EnvFile, "-f", $ComposeFile)

if (-not (Test-Path $EnvFile)) {
    throw "Le fichier .env est absent."
}

& docker compose @ComposeArgs logs --tail=100 -f
if ($LASTEXITCODE -ne 0) {
    throw "Impossible de lire les journaux Docker."
}
