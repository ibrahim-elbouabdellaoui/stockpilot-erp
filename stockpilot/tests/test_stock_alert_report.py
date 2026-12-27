from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase

from stockpilot.stockpilot.report.stockpilot_stock_alerts import (
    stockpilot_stock_alerts as report,
)


class TestStockAlertReport(FrappeTestCase):
    @patch.object(report, "_get_stock_alerts")
    @patch.object(report, "_get_company", return_value="EB")
    @patch.object(report, "_check_stock_access")
    def test_report_lists_all_alert_rules_with_current_status(
        self, check_access, get_company, get_alerts
    ):
        get_alerts.return_value = [
            frappe._dict(
                alert="ALERT-1",
                item_code="ITEM-1",
                item_name="Desk",
                warehouse="Stores - EB",
                actual_qty=2,
                threshold=5,
                is_low_stock=1,
            ),
            frappe._dict(
                alert="ALERT-2",
                item_code="ITEM-2",
                item_name="Chair",
                warehouse="Stores - EB",
                actual_qty=8,
                threshold=5,
                is_low_stock=0,
            ),
        ]

        columns, rows = report.execute({"company": "EB"})

        self.assertEqual([column["fieldname"] for column in columns][-1], "status")
        self.assertEqual([row["status"] for row in rows], ["Low Stock", "OK"])
        self.assertEqual(len(rows), 2)
        check_access.assert_called_once_with()
        get_company.assert_called_once_with("EB")
        get_alerts.assert_called_once_with("EB")
