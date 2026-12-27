# Architecture technique

```text
Navigateur
  |
  | HTTP
  v
Frontend nginx
  |
  +--> Backend Frappe/ERPNext
  +--> Socket.IO
  +--> Assets de l'application StockPilot

Backend
  +--> MariaDB
  +--> Redis Cache
  +--> Redis Queue
  +--> Redis Socket.IO
  +--> Workers et scheduler
```

L'application StockPilot est empaquetée dans une image Docker personnalisée basée sur ERPNext. La base MariaDB, Redis et les fichiers de sites sont conservés dans des volumes Docker.