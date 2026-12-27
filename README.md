# StockPilot ERP

StockPilot is an installable Frappe app that extends ERPNext for inventory and
warehouse operations. It uses ERPNext's standard Item, Item Group, Warehouse,
Stock Entry, and purchasing DocTypes rather than maintaining a second stock
ledger.

## Features

- Create, edit, search, categorize, and disable stock products from the
  StockPilot Inventory page.
- Create product categories and assign products to leaf categories.
- Record and submit Material Receipts and Material Issues from the StockPilot
  Inventory page.
- Maintain optional selling prices using ERPNext Item Price and Price List.
- Configure per-item, per-warehouse low-stock thresholds.
- View stock value and low-stock rules on a StockPilot desk page.
- Run the StockPilot Stock Alerts report to review and export active alert rules
  with current quantities and threshold status.
- Send a daily email digest to Stock Managers and System Managers when stock is
  at or below a configured threshold.

Products, categories, prices, and stock movements are saved to ERPNext's
standard Item, Item Group, Item Price, and Stock Entry records. StockPilot does
not maintain a separate inventory ledger.

## Requirements

- Frappe Framework v15 and ERPNext v15.
- An ERPNext Company named `EB` and at least one leaf Warehouse belonging to it.
- An outgoing email account in ERPNext to deliver scheduled low-stock alerts.

## Start the project development environment

The project Compose stack creates a separate local development bench and keeps
its database and bench home in Docker volumes. Copy `docker/.env.example` to
`.env` and set unique local passwords first; `.env` is ignored by Git.
The bench container disables TLS for its MariaDB command-line client because
the local database service does not provide TLS; database traffic stays on the
private Compose network. The web and Socket.IO ports bind to IPv4 loopback only
so the Windows browser can reach the site without using the failing IPv6
`localhost` route.

For a guided installation, see [docs/installation.md](docs/installation.md) or
run `.\scripts\setup.ps1` on Windows and `./scripts/setup.sh` on Linux/macOS.
The setup script prepares the bench and site; the matching `start` script runs
the development server.

```powershell
docker compose -p stockpilot-dev --env-file .env -f docker/docker-compose.yml up -d
docker compose -p stockpilot-dev --env-file .env -f docker/docker-compose.yml exec bench bash
```

In the container shell, initialize the Frappe 15 bench, install ERPNext and
StockPilot, and create the local site:

```bash
bench init --python python3.12 --skip-redis-config-generation --frappe-branch version-15 .devbench
cd .devbench
bench set-config -g db_host mariadb
bench set-config -g db_port 3306
bench set-config -g redis_cache redis://redis-cache:6379
bench set-config -g redis_queue redis://redis-queue:6379
bench set-config -g redis_socketio redis://redis-queue:6379
bench get-app --branch version-15 erpnext https://github.com/frappe/erpnext
bench get-app --branch main stockpilot https://github.com/ibrahim-elbouabdellaoui/stockpilot-erp
bench new-site stockpilot.localhost --mariadb-user-host-login-scope=% --db-root-password="$MARIADB_ROOT_PASSWORD" --admin-password="$STOCKPILOT_ADMIN_PASSWORD" --install-app erpnext
bench --site stockpilot.localhost install-app stockpilot
bench --site stockpilot.localhost set-config developer_mode 1
bench start
```

Open `http://stockpilot.localhost:8000` and sign in as `Administrator` using the
password from your local `.env`. The site and its database are separate from the
disposable `frappe_docker/pwd.yml` demo.

## Company setup

StockPilot does not create companies or hard-code a company in its inventory
logic. In ERPNext, create the project Company with the exact name **EB** if it
does not already exist, then create at least one leaf Warehouse under EB. Set
**EB** as the default Company in each user's user settings. The StockPilot
dashboard and stock movement form use that default Company.

Open the custom product, category, and stock movement screens at
`/app/stockpilot-inventory`; the dashboard is at `/app/stockpilot-dashboard`.

- **Item Manager**: create and edit products and categories.
- **Stock Manager**: record Material Receipts/Issues and maintain low-stock
  thresholds.
- **Stock User**: view inventory and stock movement history.
- **Item Manager** plus **Sales Master Manager** (with Item Price/Price List
  access): view and maintain selling prices from the product form.

Users who need both product/catalog maintenance and stock movements should have
both the **Item Manager** and **Stock Manager** roles.

## Local checks

Run the app tests from the bench:

```powershell
bench --site <your-site> run-tests --app stockpilot
```

Run the frontend page tests from the repository root with Node.js:

```bash
node --test stockpilot/tests/frontend.test.js
```

## Contributor handoff

The inventory implementation includes:
- Product management: create, edit, search, categorize, and disable products.
- Product categories, backed by ERPNext Item Groups.
- Stock entries and exits, recorded as ERPNext Material Receipts and Material
  Issues.
- Product selling prices and inventory dashboard/low-stock functionality are
  also included in the StockPilot app.

The configured local site is `stockpilot.localhost`; its company is **EB**
(El Salvador, USD). Open `http://stockpilot.localhost:8000` and sign in as
`Administrator` using the password in your own local `.env`. Do not commit or
share `.env` or its credentials. The company, site, and inventory data are
local development data, not Git-tracked project fixtures.

The configured site has no sample products or stock movements. Add test
products and categories, then exercise a Material Receipt and Material Issue
in an EB leaf Warehouse to verify the complete workflow.

Suggested continuation:

1. Run the app tests after pulling changes.
2. Add sample products/categories and validate receipt/issue operations,
   on-hand quantities, and stock movement history.
3. Verify role permissions and low-stock alerts; email alerts require an
   outgoing ERPNext email account.
4. Continue the supplier/purchase-order and any remaining reporting work if
   those are part of the team's overall project scope.

See [docs/requirements.md](docs/requirements.md) and
[docs/architecture.md](docs/architecture.md) for implementation details.
