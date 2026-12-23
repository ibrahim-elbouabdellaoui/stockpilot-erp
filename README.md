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
- Send a daily email digest to Stock Managers and System Managers when stock is
  at or below a configured threshold.

Products, categories, prices, and stock movements are saved to ERPNext's
standard Item, Item Group, Item Price, and Stock Entry records. StockPilot does
not maintain a separate inventory ledger.

## Requirements

- Frappe Framework v15 and ERPNext v15.
- An ERPNext Company named `EB` and at least one leaf Warehouse belonging to it.
- An outgoing email account in ERPNext to deliver scheduled low-stock alerts.

## Install in a development bench

From an existing Frappe bench that has ERPNext v15 available:

```powershell
bench get-app --branch elhassane stockpilot https://github.com/ibrahim-elbouabdellaoui/stockpilot-erp
bench --site <your-site> install-app stockpilot
bench --site <your-site> migrate
bench start
```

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

See [docs/requirements.md](docs/requirements.md) and
[docs/architecture.md](docs/architecture.md) for implementation details.
