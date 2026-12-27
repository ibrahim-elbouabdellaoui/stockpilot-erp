from contextlib import ExitStack
from unittest.mock import patch

import frappe
from frappe.exceptions import ValidationError
from frappe.tests.utils import FrappeTestCase

from stockpilot.stock_management.api import _get_low_stock_items, _get_stock_alerts
from stockpilot.stock_management.stock_movements import _validate_movement_inputs


class TestDashboardAlertData(FrappeTestCase):
    def test_dashboard_alert_query_includes_rules_above_and_below_threshold(self):
        alerts = [
            frappe._dict(alert="ALERT-1", is_low_stock=1),
            frappe._dict(alert="ALERT-2", is_low_stock=0),
        ]
        with ExitStack() as stack:
            warehouses = stack.enter_context(
                patch(
                    "stockpilot.stock_management.api._get_permitted_warehouses",
                    return_value=["Warehouse - EB"],
                )
            )
            items = stack.enter_context(
                patch(
                    "stockpilot.stock_management.api._get_permitted_item_codes",
                    return_value=["ITEM-1", "ITEM-2"],
                )
            )
            query = stack.enter_context(
                patch(
                    "stockpilot.stock_management.api.frappe.db.sql",
                    return_value=alerts,
                )
            )
            result = _get_stock_alerts("EB")

        self.assertEqual(result, alerts)
        sql = query.call_args.args[0]
        self.assertIn("CASE", sql)
        self.assertNotIn("AND COALESCE(bin.actual_qty, 0) <= alert.threshold", sql)
        warehouses.assert_called_once_with("EB")
        items.assert_called_once_with()

    def test_low_stock_query_keeps_only_triggered_rules(self):
        with ExitStack() as stack:
            stack.enter_context(
                patch(
                    "stockpilot.stock_management.api._get_permitted_warehouses",
                    return_value=["Warehouse - EB"],
                )
            )
            stack.enter_context(
                patch(
                    "stockpilot.stock_management.api._get_permitted_item_codes",
                    return_value=["ITEM-1"],
                )
            )
            query = stack.enter_context(
                patch(
                    "stockpilot.stock_management.api.frappe.db.sql",
                    return_value=[],
                )
            )
            _get_low_stock_items("EB")

        self.assertIn(
            "AND COALESCE(bin.actual_qty, 0) <= alert.threshold",
            query.call_args.args[0],
        )


class TestStockAlert(FrappeTestCase):
    def test_negative_threshold_is_rejected(self):
        alert = frappe.get_doc(
            {
                "doctype": "Stock Alert",
                "threshold": -1,
            }
        )

        with self.assertRaises(ValidationError):
            alert.validate()

    def test_non_finite_threshold_is_rejected(self):
        for threshold in (float("nan"), float("inf"), float("-inf")):
            with self.subTest(threshold=threshold):
                alert = frappe.get_doc(
                    {
                        "doctype": "Stock Alert",
                        "threshold": threshold,
                    }
                )

                with self.assertRaisesRegex(ValidationError, "Low Stock Threshold"):
                    alert.validate()


class TestStockMovementValidation(FrappeTestCase):
    def test_material_receipt_requires_rate(self):
        with self.assertRaises(ValidationError):
            _validate_movement_inputs("Material Receipt", 2)

    def test_stock_movement_requires_positive_quantity(self):
        with self.assertRaises(ValidationError):
            _validate_movement_inputs("Material Issue", 0)

    def test_material_issue_does_not_require_rate(self):
        self.assertEqual(_validate_movement_inputs("Material Issue", 2), (2, None))

    def test_unknown_movement_type_is_rejected(self):
        with self.assertRaises(ValidationError):
            _validate_movement_inputs("Other", 2)

    def test_invalid_rate_is_rejected(self):
        with self.assertRaises(ValidationError):
            _validate_movement_inputs("Material Receipt", 2, "not-a-number")

    def test_negative_receipt_rate_is_rejected(self):
        with self.assertRaises(ValidationError):
            _validate_movement_inputs("Material Receipt", 2, -1)
