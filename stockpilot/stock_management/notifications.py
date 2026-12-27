from html import escape

import frappe
from frappe import _

from stockpilot.stock_management.api import _get_low_stock_items


def send_low_stock_alerts():
    alerts = frappe.db.sql(
        """
        SELECT DISTINCT warehouse.company
        FROM `tabStock Alert` AS alert
        INNER JOIN `tabWarehouse` AS warehouse ON warehouse.name = alert.warehouse
        WHERE alert.enabled = 1
        """,
        pluck=True,
    )
    low_stock_items = []
    for company in alerts:
        low_stock_items.extend(_get_low_stock_items(company))

    if not low_stock_items:
        return

    role_rows = frappe.get_all(
        "Has Role",
        filters={"role": ["in", ["Stock Manager", "System Manager"]]},
        pluck="parent",
    )
    user_names = sorted(set(role_rows) - {"Guest"})
    users = frappe.get_all(
        "User",
        filters={"name": ["in", user_names], "enabled": 1},
        fields=["name", "email"],
    ) if user_names else []
    sent_to_recipient = False
    for user in users:
        if not user.email:
            continue

        visible_items = [
            item
            for item in low_stock_items
            if frappe.has_permission("Company", ptype="read", doc=item.company, user=user.name)
            and frappe.has_permission(
                "Warehouse", ptype="read", doc=item.warehouse, user=user.name
            )
            and frappe.has_permission("Item", ptype="read", doc=item.item_code, user=user.name)
        ]
        if not visible_items:
            continue

        rows = "".join(
            "<tr>"
            f"<td>{escape(item.item_name or item.item_code)}</td>"
            f"<td>{escape(item.warehouse)}</td>"
            f"<td>{item.actual_qty}</td>"
            f"<td>{item.threshold}</td>"
            "</tr>"
            for item in visible_items
        )
        headers = "".join(
            f"<th>{escape(label)}</th>"
            for label in (
                _("Item"),
                _("Warehouse"),
                _("Available Qty"),
                _("Threshold"),
            )
        )
        message = (
            "<p>{}</p>".format(
                escape(_("Available quantities are at or below their configured thresholds."))
            )
            + f"<table><thead><tr>{headers}</tr></thead>"
            f"<tbody>{rows}</tbody></table>"
        )

        frappe.sendmail(
            recipients=[user.email],
            subject=_("StockPilot: {0} low-stock alert(s)").format(len(visible_items)),
            message=message,
        )
        sent_to_recipient = True

    if not sent_to_recipient:
        frappe.log_error(
            message=_("Low-stock items were found, but no Stock Manager or System Manager can access them."),
            title="StockPilot: Low-Stock Alert Recipients Missing",
        )