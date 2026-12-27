$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$FrappeRoot = Join-Path $ProjectRoot ".local\frappe_docker"
$DockerRoot = Join-Path $ProjectRoot "docker"

if (-not (Test-Path $FrappeRoot)) {
    throw "L'installation n'est pas initialisee. Executez d'abord scripts/setup.ps1."
}

Set-Location $FrappeRoot
$Args = @("-f", "compose.yaml")
if (Test-Path "overrides/compose.mariadb.yaml") { $Args += @("-f", "overrides/compose.mariadb.yaml") }
if (Test-Path "overrides/compose.redis.yaml") { $Args += @("-f", "overrides/compose.redis.yaml") }
$Args += @("-f", (Join-Path $DockerRoot "docker-compose.yml"))
& docker compose @Args up -d
