# StockPilot ERP

StockPilot est un ERP open source de gestion des stocks, des entrepôts, des produits, des fournisseurs et des approvisionnements, basé sur ERPNext/Frappe.

## Contenu

- `docker/` : Dockerfile et surcharge Compose pour intégrer l'application Frappe
- `docs/` : description fonctionnelle, exigences et procédure d'installation
- `scripts/` : scripts d'installation automatisée pour Windows et Linux/macOS
- `stockpilot/` : application Frappe personnalisée StockPilot

## Installation rapide

### Windows (PowerShell)

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\scripts\setup.ps1
```

### Linux/macOS

```bash
chmod +x scripts/setup.sh scripts/start.sh scripts/stop.sh
./scripts/setup.sh
```

Prérequis : Docker Desktop ou Docker Engine, Docker Compose et Git.

Après l'installation, ouvrez <http://localhost:8080>.

Consultez le guide détaillé dans [docs/installation.md](docs/installation.md).
