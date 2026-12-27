# Installation de StockPilot

StockPilot utilise Frappe Framework 15 et ERPNext 15. L'environnement de
développement est fourni par Docker Compose ; MariaDB et les données du bench
sont conservées dans des volumes Docker.

## Prérequis

- Docker Desktop avec le backend WSL 2 sous Windows, ou Docker Engine sous
  Linux/macOS.
- Docker Compose v2.
- Git.
- Au moins 8 Go de mémoire disponibles pour Docker.

Vérifiez les outils avant de continuer :

```powershell
docker version
docker compose version
git --version
```

## Installation automatique

Depuis la racine du dépôt, lancez le script adapté à votre système :

**Windows PowerShell**

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\scripts\setup.ps1
```

**Linux/macOS**

```bash
chmod +x scripts/*.sh
./scripts/setup.sh
```

Au premier lancement, le script copie `docker/.env.example` vers `.env` puis
s'arrête. Remplacez les deux valeurs d'exemple par des mots de passe locaux,
puis relancez le script. Le fichier `.env` est ignoré par Git.

Le script démarre MariaDB et Redis, initialise un bench Frappe 15, récupère
ERPNext 15 et StockPilot depuis la branche `main`, puis crée le site
`stockpilot.localhost`. Il conserve les volumes et ne supprime jamais une base
existante.

## Démarrer et arrêter l'application

Une fois l'installation terminée :

```powershell
.\scripts\start.ps1
```

ou :

```bash
./scripts/start.sh
```

Le serveur reste attaché au terminal. Utilisez `Ctrl+C` pour l'arrêter, puis
lancez le script `stop` pour arrêter les conteneurs sans supprimer les données.
L'interface est disponible sur <http://stockpilot.localhost:8000> ; connectez-
vous avec `Administrator` et le mot de passe défini par
`STOCKPILOT_ADMIN_PASSWORD` dans `.env`.

Pour consulter les journaux des conteneurs :

```powershell
.\scripts\logs.ps1
```

```bash
./scripts/logs.sh
```

## Installation manuelle

Copiez `docker/.env.example` vers `.env`, remplacez les mots de passe, puis
démarrez les services :

```bash
docker compose -p stockpilot-dev --env-file .env \
  -f docker/docker-compose.yml up -d
docker compose -p stockpilot-dev --env-file .env \
  -f docker/docker-compose.yml exec bench bash
```

Dans le conteneur `bench`, exécutez :

```bash
bench init --python python3.12 --skip-redis-config-generation \
  --frappe-branch version-15 .devbench
cd .devbench
bench set-config -g db_host mariadb
bench set-config -g db_port 3306
bench set-config -g redis_cache redis://redis-cache:6379
bench set-config -g redis_queue redis://redis-queue:6379
bench set-config -g redis_socketio redis://redis-queue:6379
bench get-app --branch version-15 erpnext https://github.com/frappe/erpnext
bench get-app --branch main stockpilot \
  https://github.com/ibrahim-elbouabdellaoui/stockpilot-erp
bench new-site stockpilot.localhost --mariadb-user-host-login-scope=% \
  --db-root-password="$MARIADB_ROOT_PASSWORD" \
  --admin-password="$STOCKPILOT_ADMIN_PASSWORD" --install-app erpnext
bench --site stockpilot.localhost install-app stockpilot
bench --site stockpilot.localhost set-config developer_mode 1
bench --site stockpilot.localhost migrate
bench build --app stockpilot
```

Quittez le shell, puis lancez `scripts/start` pour démarrer le serveur.

## Commandes utiles

- Redémarrer : `scripts/start.ps1` ou `scripts/start.sh`.
- Arrêter les conteneurs sans effacer les données : `scripts/stop.ps1` ou
  `scripts/stop.sh`.
- Afficher les journaux Compose : `scripts/logs.ps1` ou `scripts/logs.sh`.
- Exécuter les tests depuis le conteneur : `bench --site stockpilot.localhost
  run-tests --app stockpilot`.

`docker compose down -v` supprime les volumes et les données MariaDB ; ne
l'utilisez que si vous souhaitez réinitialiser complètement l'environnement.
