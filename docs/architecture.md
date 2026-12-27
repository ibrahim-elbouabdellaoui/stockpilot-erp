# StockPilot architecture

StockPilot is a Frappe app that extends ERPNext v15. ERPNext remains the source
of truth for product, warehouse, purchasing, and stock-ledger data.

## ERPNext responsibilities

- `Item` and `Item Group`: product records, categories, units of measure, and
  prices.
- `Warehouse`: stock locations.
- `Stock Entry`: material receipts, issues, and transfers.
- `Stock Balance` and `Stock Ledger` reports: inventory quantities, value, and
  movement history.
- ERPNext permissions: access to the underlying stock and purchasing records.

## StockPilot responsibilities

- `Stock Alert` DocType: unique Item/Warehouse threshold configuration, editable
  by Stock Managers.
- `stock_management.api`: role-protected inventory summary and active
  Item/Warehouse alert rules, including current quantity and threshold status,
  for the dashboard. The low-stock notification query continues to return only
  rules whose quantity is at or below threshold.
- `stock_management.catalog`: product and category operations backed by
  ERPNext Item, Item Group, Item Price, and Price List documents. Item/category
  edits require the ERPNext Item Manager role; optional prices also require
  standard Item Price permissions.
- `stock_management.stock_movements`: guarded Material Receipt and Material
  Issue creation backed by submitted ERPNext Stock Entries.
- `stock_management.notifications`: daily low-stock email digest.
- `StockPilot Stock Alerts` Script Report: current quantities and threshold
  status for active alert rules in the selected permitted Company.
- `stockpilot-inventory` Desk Page: product and category management, receipt
  and issue forms, and recent movement history.
- `stockpilot-dashboard` Desk Page: summary cards, active alert rules, and
  shortcuts to inventory records and reports.

The app reads submitted stock balances from ERPNext's `Bin` records. Its
receipt/issue forms create standard ERPNext Stock Entries, so there is no
parallel inventory table or stock ledger.

## Request and alert flow

1. A Stock Manager configures an Item, a leaf Warehouse, and a non-negative
   threshold in Stock Alert.
2. ERPNext applies submitted Stock Entries to its stock ledger and `Bin`
   balances.
3. The dashboard reads `Bin` quantities and stock value for the viewer's
   default Company.
4. The daily scheduler compares enabled thresholds with the related warehouse
   balances and emails a digest to Stock Managers and System Managers.