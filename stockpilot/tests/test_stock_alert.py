import frappe
from frappe.exceptions import ValidationError
from frappe.tests.utils import FrappeTestCase

from stockpilot.stock_management.stock_movements import _validate_movement_inputs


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
