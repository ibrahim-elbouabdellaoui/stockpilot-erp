# StockPilot ERP

StockPilot is an installable Frappe app that extends ERPNext for inventory and
warehouse operations. It uses ERPNext's standard Item, Item Group, Warehouse,
Stock Entry, and purchasing DocTypes rather than maintaining a second stock
ledger.

## Features

- Manage products and categories with ERPNext Items and Item Groups.
- Record stock receipts, issues, and transfers with ERPNext Stock Entries.
- Configure per-item, per-warehouse low-stock thresholds.
- View stock value and low-stock rules on a StockPilot desk page.
- Send a daily email digest to Stock Managers and System Managers when stock is
  at or below a configured threshold.

## Requirements

- Frappe Framework v15 and ERPNext v15.
- A site with ERPNext installed and at least one Company and leaf Warehouse.
- An outgoing email account in ERPNext to deliver scheduled low-stock alerts.

## Install in a development bench

From an existing Frappe bench that has ERPNext v15 available:

```powershell
bench get-app --branch main stockpilot https://github.com/ibrahim-elbouabdellaoui/stockpilot-erp
bench --site <your-site> install-app stockpilot
bench --site <your-site> migrate
bench start
```

Set each dashboard user's default Company in their user settings. Open the
**StockPilot Dashboard** at `/app/stockpilot-dashboard`. Give users the ERPNext
**Stock User** role to view stock information; users who create or maintain
thresholds also need **Stock Manager**.

## Local checks

Run the app tests from the bench:

```powershell
bench --site <your-site> run-tests --app stockpilot
```

See [docs/requirements.md](docs/requirements.md) and
[docs/architecture.md](docs/architecture.md) for implementation details.
