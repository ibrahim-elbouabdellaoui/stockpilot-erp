# StockPilot requirements

## Functional requirements

1. Use ERPNext Items and Item Groups to create, edit, categorize, and price
   products.
2. Use ERPNext Warehouses and Stock Entries to record stock receipts, issues,
   and transfers. Submitted Stock Entries must update ERPNext stock balances.
3. Let Stock Managers configure one low-stock threshold for each Item and leaf
   Warehouse.
4. Show active stock item count, stock value for the user's default Company,
   and configured low-stock rules on the StockPilot Dashboard.
5. Show which configured rules have available quantity at or below their
   threshold.
6. Send a daily email digest to users with the Stock Manager or System Manager
   role when low-stock rules are triggered.

## Access and prerequisites

- ERPNext v15 and Frappe v15 must be installed on the site.
- Dashboard viewers need the Stock User, Stock Manager, or System Manager role
  and a default Company set in their user settings.
- Creating and editing Stock Alert records requires Stock Manager or System
  Manager.
- ERPNext must have a Company and at least one leaf Warehouse.
- An outgoing email account must be configured for scheduled email delivery.

## Acceptance checks

- A stock-tracked Item can be selected for an alert; disabled or non-stock Items
  are rejected.
- Warehouse groups and duplicate Item/Warehouse alert rules are rejected.
- Negative thresholds are rejected; zero is allowed for out-of-stock alerts.
- A submitted ERPNext stock receipt or issue changes the quantity used by the
  dashboard and low-stock evaluation.
- The dashboard displays stock value only for the user's default Company.
- The scheduled digest includes only enabled rules whose available quantity is
  at or below the threshold.