from contextlib import ExitStack
from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase

from stockpilot.stock_management import notifications


class TestLowStockNotifications(FrappeTestCase):
    def setUp(self):
        super().setUp()
        self.alert = frappe._dict(
            company="EB",
            item_code="ITEM-1",
            item_name="<Widget & Co>",
            warehouse="<Stores - EB>",
            actual_qty=0,
            threshold=2,
        )
        self.user = frappe._dict(name="manager@example.com", email="manager@example.com")

    def _run_notifications(self, alerts, has_permission):
        stack = ExitStack()
        self.addCleanup(stack.close)
        stack.enter_context(
            patch.object(notifications.frappe.db, "sql", return_value=["EB"])
        )
        low_stock_items = stack.enter_context(
            patch.object(notifications, "_get_low_stock_items", return_value=alerts)
        )
        get_all = stack.enter_context(
            patch.object(
                notifications.frappe,
                "get_all",
                side_effect=[
                    ["manager@example.com", "manager@example.com", "Guest"],
                    [self.user],
                ],
            )
        )
        permission = stack.enter_context(
            patch.object(notifications.frappe, "has_permission", side_effect=has_permission)
        )
        sendmail = stack.enter_context(patch.object(notifications.frappe, "sendmail"))
        log_error = stack.enter_context(patch.object(notifications.frappe, "log_error"))

        notifications.send_low_stock_alerts()
        return low_stock_items, get_all, permission, sendmail, log_error

    def test_digest_sends_escaped_alerts_to_unique_authorized_recipients(self):
        _, get_all, _, sendmail, log_error = self._run_notifications(
            [self.alert],
            lambda *args, **kwargs: True,
        )

        self.assertEqual(get_all.call_count, 2)
        self.assertEqual(
            get_all.call_args_list[0].kwargs["filters"]["role"],
            ["in", ["Stock Manager", "System Manager"]],
        )
        self.assertEqual(
            get_all.call_args_list[1].kwargs["filters"]["name"],
            ["in", ["manager@example.com"]],
        )
        sendmail.assert_called_once()
        self.assertEqual(sendmail.call_args.kwargs["recipients"], ["manager@example.com"])
        self.assertIn("&lt;Widget &amp; Co&gt;", sendmail.call_args.kwargs["message"])
        self.assertIn("&lt;Stores - EB&gt;", sendmail.call_args.kwargs["message"])
        self.assertNotIn("<Widget & Co>", sendmail.call_args.kwargs["message"])
        log_error.assert_not_called()

    def test_digest_does_not_send_items_the_recipient_cannot_read(self):
        _, _, permission, sendmail, log_error = self._run_notifications(
            [self.alert],
            lambda doctype, **kwargs: doctype != "Item",
        )

        self.assertTrue(any(call.args[0] == "Item" for call in permission.call_args_list))
        sendmail.assert_not_called()
        log_error.assert_called_once()

    def test_digest_skips_recipient_lookup_when_no_low_stock_items_exist(self):
        low_stock_items, get_all, _, sendmail, log_error = self._run_notifications(
            [],
            lambda *args, **kwargs: True,
        )

        low_stock_items.assert_called_once_with("EB")
        get_all.assert_not_called()
        sendmail.assert_not_called()
        log_error.assert_not_called()
