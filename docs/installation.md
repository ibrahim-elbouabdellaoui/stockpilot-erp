# Installation de StockPilot

## Méthode recommandée : Docker

La procédure utilise les fichiers Compose officiels de `frappe_docker`, puis construit une image ERPNext contenant l'application locale StockPilot.

La surcharge Compose utilise cette image locale pour tous les services ERPNext et la politique `missing` : Docker ne tente donc pas de télécharger `stockpilot-erpnext` depuis Docker Hub. L'image est basée sur ERPNext `v16.64.1`, en cohérence avec la version attendue par le Compose de `frappe_docker` et son service `configurator`.

### 1. Installer les prérequis

**Windows**

1. Installer Docker Desktop.
2. Activer WSL 2 pendant l'installation.
3. Installer Git for Windows.
4. Ouvrir PowerShell et vérifier :

```powershell
docker version
docker compose version
git --version
```

**Linux**

```bash
sudo apt update
sudo apt install -y git curl ca-certificates
curl -fsSL https://get.docker.com | sh
sudo usermod -aG docker "$USER"
```

Démarrer une nouvelle session puis vérifier `docker version` et `docker compose version`.

**macOS**

1. Installer Docker Desktop.
2. Installer Git avec les outils Xcode ou Homebrew.

### 2. Installation automatique

Depuis la racine du dépôt :

**Windows**

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\scripts\setup.ps1
```

**Linux/macOS**

```bash
chmod +x scripts/*.sh
./scripts/setup.sh
```

Le script :

1. vérifie Docker, Compose et Git ;
2. récupère `frappe_docker` ;
3. construit l'image StockPilot ;
4. démarre MariaDB, Redis et ERPNext ;
5. crée le site `stockpilot.localhost` ;
6. installe ERPNext puis l'application StockPilot ;
7. construit les assets.

Lors d'une reprise après changement du module Frappe, il invalide aussi la carte globale des modules mise en cache par Redis afin que la liste `modules.txt` de l'image actuelle soit utilisée.

Accès : <http://localhost:8080>

### 3. Identifiants initiales

La configuration interactive du script demande :

- le mot de passe administrateur ERPNext ;
- le mot de passe root MariaDB. Il doit correspondre à `DB_PASSWORD` dans `.local/frappe_docker/.env`.

Sur un volume MariaDB existant, le mot de passe est celui défini lors de sa première initialisation. Modifier `DB_PASSWORD` dans `.env` ou le saisir différemment ne change pas le mot de passe stocké dans MariaDB. Dans la configuration initiale issue de `frappe_docker`, cette valeur peut être `123` si elle n'a pas été personnalisée. Le script vérifie maintenant l'accès MariaDB avant de créer ou migrer le site et s'arrête en cas d'erreur.

Pour éviter de saisir les mots de passe, ils peuvent être définis par variables d'environnement :

**Windows**

```powershell
$env:ADMIN_PASSWORD = "VotreMotDePasse"
$env:DB_ROOT_PASSWORD = "VotreMotDePasseDB"
.\scripts\setup.ps1
```

**Linux/macOS**

```bash
ADMIN_PASSWORD="VotreMotDePasse" DB_ROOT_PASSWORD="VotreMotDePasseDB" ./scripts/setup.sh
```

Ne commitez jamais les mots de passe dans le dépôt.

Le script transmet aussi le mot de passe fourni au service MariaDB lors d'une première initialisation. Réutilisez le même mot de passe lors d'une reprise d'installation.

### 4. Commandes quotidiennes

**Windows**

```powershell
.\scripts\start.ps1
.\scripts\stop.ps1
.\scripts\logs.ps1
```

**Linux/macOS**

```bash
./scripts/start.sh
./scripts/stop.sh
./scripts/logs.sh
```

## Installation manuelle

```bash
git clone https://github.com/frappe/frappe_docker.git .local/frappe_docker

docker build \
  -f docker/Dockerfile \
  -t stockpilot-erpnext:v16.64.1 \
  stockpilot

cd .local/frappe_docker
cp example.env .env

docker compose \
  -f compose.yaml \
  -f overrides/compose.mariadb.yaml \
  -f overrides/compose.redis.yaml \
  -f ../../docker/docker-compose.yml \
  up -d
```

Dans les versions de `frappe_docker`, les noms de fichiers des overrides Redis peuvent varier. Le script automatique adapte la sélection aux fichiers disponibles.

Puis utiliser la console ERPNext pour créer le site et installer l'application :

```bash
docker compose exec backend bench new-site stockpilot.localhost \
  --db-root-password <MOT_DE_PASSE_DB> \
  --admin-password <MOT_DE_PASSE_ADMIN> \
  --install-app stockpilot

docker compose exec backend bench --site stockpilot.localhost migrate
docker compose exec backend bench build --app stockpilot
```

## Mise à jour de l'application

Reconstruire l'image après toute modification de `stockpilot/` :

```powershell
docker build -f docker/Dockerfile -t stockpilot-erpnext:v16.64.1 stockpilot
```

Puis relancer les conteneurs avec le script `start`.

## Dépannage

### Docker Desktop n'est pas démarré

Redémarrer Docker Desktop, attendre l'état "Running", puis relancer le script.

### Le site n'est pas accessible

```bash
docker compose ps
docker compose logs --tail=100 backend frontend
```

L'interface est accessible sur `http://localhost:8080`. Utiliser HTTP, pas HTTPS.

### Réinitialisation complète

**Attention : cette opération supprime les volumes MariaDB et les données ERPNext.**

```bash
cd .local/frappe_docker
docker compose down -v --remove-orphans
docker volume prune
```
