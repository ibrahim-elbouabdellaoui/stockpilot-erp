import frappe
from frappe.exceptions import ValidationError
from frappe.tests.utils import FrappeTestCase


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
