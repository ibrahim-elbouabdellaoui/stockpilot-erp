$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $PSScriptRoot
$DockerRoot = Join-Path $ProjectRoot "docker"
$FrappeRoot = Join-Path $ProjectRoot ".local\frappe_docker"

function Assert-Command([string]$Name) {
    if (-not (Get-Command $Name -ErrorAction SilentlyContinue)) {
        throw "Commande obligatoire introuvable : $Name"
    }
}

Assert-Command "git"
Assert-Command "docker"

docker version *> $null
if ($LASTEXITCODE -ne 0) {
    throw "Docker n'est pas accessible. Demarrez Docker Desktop et relancez le script."
}

docker compose version *> $null
if ($LASTEXITCODE -ne 0) {
    throw "Docker Compose v2 est requis."
}

New-Item -ItemType Directory -Force -Path (Join-Path $ProjectRoot ".local") *> $null

if (-not (Test-Path (Join-Path $FrappeRoot ".git"))) {
    if (Test-Path $FrappeRoot) {
        Remove-Item -Recurse -Force $FrappeRoot
    }
    git clone https://github.com/frappe/frappe_docker.git $FrappeRoot
}

if (-not $env:DB_ROOT_PASSWORD) {
    $SecureDbPassword = Read-Host "Mot de passe root MariaDB" -AsSecureString
    $env:DB_ROOT_PASSWORD = [Net.NetworkCredential]::new("", $SecureDbPassword).Password
}
if (-not $env:ADMIN_PASSWORD) {
    $SecureAdminPassword = Read-Host "Mot de passe administrateur ERPNext" -AsSecureString
    $env:ADMIN_PASSWORD = [Net.NetworkCredential]::new("", $SecureAdminPassword).Password
}

Set-Location $FrappeRoot
if (-not (Test-Path ".env")) {
    if (Test-Path "example.env") {
        Copy-Item "example.env" ".env"
    }
}

Write-Host "Construction de l'image StockPilot..."
Set-Location $ProjectRoot
docker build -f (Join-Path $DockerRoot "Dockerfile") -t "stockpilot-erpnext:v16.64.1" (Join-Path $ProjectRoot "stockpilot")
if ($LASTEXITCODE -ne 0) { throw "La construction de l'image StockPilot a echoue." }

Set-Location $FrappeRoot
$ComposeArgs = @("-f", "compose.yaml")

if (Test-Path "overrides/compose.mariadb.yaml") {
    $ComposeArgs += @("-f", "overrides/compose.mariadb.yaml")
}
if (Test-Path "overrides/compose.redis.yaml") {
    $ComposeArgs += @("-f", "overrides/compose.redis.yaml")
}

$ComposeArgs += @("-f", (Join-Path $DockerRoot "docker-compose.yml"))
$env:DB_PASSWORD = $env:DB_ROOT_PASSWORD
Write-Host "Demarrage des conteneurs..."
& docker compose @ComposeArgs up -d
if ($LASTEXITCODE -ne 0) { throw "Le demarrage des conteneurs a echoue." }

& docker compose @ComposeArgs exec -T db mariadb --user=root "--password=$env:DB_ROOT_PASSWORD" --execute "SELECT 1" *> $null
if ($LASTEXITCODE -ne 0) {
    throw "Mot de passe MariaDB refuse. Pour un volume deja initialise, utilisez le mot de passe DB_PASSWORD present dans .local\frappe_docker\.env. Changer DB_PASSWORD ne modifie pas le mot de passe d'un volume existant."
}

$SiteExists = $false
& docker compose @ComposeArgs exec -T backend test -f sites/stockpilot.localhost/site_config.json
if ($LASTEXITCODE -eq 0) { $SiteExists = $true }

if (-not $SiteExists) {
    Write-Host "Creation du site stockpilot.localhost..."
    & docker compose @ComposeArgs exec -T backend bench new-site stockpilot.localhost `
        --db-root-password $env:DB_ROOT_PASSWORD `
        --admin-password $env:ADMIN_PASSWORD
    if ($LASTEXITCODE -ne 0) { throw "La creation du site StockPilot a echoue." }
}

& docker compose @ComposeArgs exec -T redis-cache redis-cli DEL "None|app_modules" *> $null
if ($LASTEXITCODE -ne 0) { throw "Impossible d'invalider le cache des modules Frappe." }

$InstalledApps = & docker compose @ComposeArgs exec -T backend bench --site stockpilot.localhost list-apps
if ($LASTEXITCODE -ne 0) {
    throw "Le site existe mais sa base est inaccessible ou incomplete. Aucune donnee n'a ete supprimee. Verifiez le site avant de le recreer."
}

if (($InstalledApps -join "`n") -notmatch "(?m)^erpnext\s*$") {
    Write-Host "Installation d'ERPNext..."
    & docker compose @ComposeArgs exec -T backend bench --site stockpilot.localhost install-app erpnext
    if ($LASTEXITCODE -ne 0) { throw "L'installation d'ERPNext a echoue." }
    $InstalledApps += "erpnext"
}

if (($InstalledApps -join "`n") -notmatch "(?m)^stockpilot\s*$") {
    Write-Host "Installation de l'application StockPilot..."
    & docker compose @ComposeArgs exec -T backend bench --site stockpilot.localhost install-app stockpilot
    if ($LASTEXITCODE -ne 0) { throw "L'installation de l'application StockPilot a echoue." }
}

& docker compose @ComposeArgs exec -T backend bench --site stockpilot.localhost migrate
if ($LASTEXITCODE -ne 0) { throw "La migration du site StockPilot a echoue." }

& docker compose @ComposeArgs exec -T backend bench build --app stockpilot
if ($LASTEXITCODE -ne 0) { throw "La compilation des assets StockPilot a echoue." }

Write-Host ""
Write-Host "StockPilot est disponible sur http://localhost:8080"
Write-Host "Utilisateur : Administrator"
