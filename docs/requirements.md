# Prérequis logiciels

## Obligatoire

| Outil | Version recommandée | Vérification |
|---|---:|---|
| Docker Desktop (Windows/macOS) ou Docker Engine (Linux) | récent | `docker version` |
| Docker Compose v2 | inclus avec Docker Desktop | `docker compose version` |
| Git | 2.x | `git --version` |
| Navigateur web | récent | - |

## Ressources recommandées

- 4 Go de RAM disponibles pour Docker, 8 Go recommandés
- 20 Go d'espace disque libre
- CPU 64 bits avec virtualisation activée
- Ports disponibles : `80`, `443`, `8080`, `3306`

Sur Windows, Docker Desktop doit être configuré pour utiliser le backend WSL 2.

## Ports StockPilot

| Service | Port local |
|---|---:|
| ERPNext/StockPilot | 8080 (localhost:8080) |
| MariaDB | uniquement réseau Docker |
| Redis | uniquement réseau Docker |

## Développement optionnel

Pour développer hors conteneur, ERPNext nécessite normalement Linux, Python 3.10/3.11, Node.js, Redis et MariaDB. Docker est la méthode recommandée pour ce projet.