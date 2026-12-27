# StockPilot requirements

## Functional requirements

1. Provide StockPilot screens to create, edit, search, and disable stock
   products using ERPNext Items.
2. Provide category creation and product assignment using ERPNext Item Groups.
3. Allow optional selling-price maintenance through ERPNext Item Price and a
   selling Price List.
4. Provide StockPilot workflows to submit Material Receipts and Material Issues
   as ERPNext Stock Entries. Submitted entries must update ERPNext stock
   balances.
5. Let Stock Managers configure one low-stock threshold for each Item and leaf
   Warehouse.
6. Show active stock item count, stock value for the user's default Company,
   and configured low-stock rules on the StockPilot Dashboard.
7. Show which configured rules have available quantity at or below their
   threshold.
8. Send a daily email digest to users with the Stock Manager or System Manager
   role when low-stock rules are triggered.
9. Provide an exportable report of active Item/Warehouse alert rules, current
   quantities, thresholds, and low-stock status for an accessible Company.

## Access and prerequisites

- ERPNext v15 and Frappe v15 must be installed on the site.
- Product and category write access requires the ERPNext Item Manager role.
- Stock movement and Stock Alert write access requires Stock Manager or System
  Manager.
- Dashboard viewers need the Stock User, Stock Manager, or System Manager role
  and a default Company set in their user settings.
- Selling-price write access requires ERPNext Item Price and Price List
  permissions (normally Sales Master Manager) in addition to Item Manager
  access to the product form.
- ERPNext must have the project Company named `EB` and at least one leaf
  Warehouse belonging to EB.
- Each StockPilot dashboard and stock-movement user must have EB set as their
  default Company.
- An outgoing email account must be configured for scheduled email delivery.

## Acceptance checks

- A stock-tracked Item can be selected for an alert; disabled or non-stock Items
  are rejected.
- Products can be created and edited through StockPilot and are stored as
  standard ERPNext Items.
- Categories can be created through StockPilot and are stored as ERPNext Item
  Groups; products can only be assigned to leaf groups.
- A Stock Manager can submit a Material Receipt or Material Issue through
  StockPilot, and ERPNext creates the corresponding submitted Stock Entry.
- Warehouse groups and duplicate Item/Warehouse alert rules are rejected.
- Negative thresholds are rejected; zero is allowed for out-of-stock alerts.
- A submitted ERPNext stock receipt or issue changes the quantity used by the
  dashboard and low-stock evaluation.
- The dashboard displays stock value only for the user's default Company.
- The Stock Alert report lists active rules for the selected accessible Company
  and indicates whether each threshold is currently reached.
- The scheduled digest includes only enabled rules whose available quantity is
  at or below the threshold.
