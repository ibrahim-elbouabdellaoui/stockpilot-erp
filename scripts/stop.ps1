$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$FrappeRoot = Join-Path $ProjectRoot ".local\frappe_docker"
$DockerRoot = Join-Path $ProjectRoot "docker"

Set-Location $FrappeRoot
$Args = @("-f", "compose.yaml")
if (Test-Path "overrides/compose.mariadb.yaml") { $Args += @("-f", "overrides/compose.mariadb.yaml") }
if (Test-Path "overrides/compose.redis.yaml") { $Args += @("-f", "overrides/compose.redis.yaml") }
$Args += @("-f", (Join-Path $DockerRoot "docker-compose.yml"))
& docker compose @Args down
