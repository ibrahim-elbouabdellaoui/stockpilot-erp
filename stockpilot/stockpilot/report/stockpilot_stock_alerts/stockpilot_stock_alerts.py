import frappe
from frappe import _

from stockpilot.stock_management.api import (
    _check_stock_access,
    _get_company,
    _get_stock_alerts,
)


def execute(filters=None):
    filters = frappe._dict(filters or {})
    _check_stock_access()
    company = _get_company(filters.get("company"))
    alerts = _get_stock_alerts(company)

    columns = [
        {
            "label": _("Alert"),
            "fieldname": "alert",
            "fieldtype": "Link",
            "options": "Stock Alert",
            "width": 150,
        },
        {
            "label": _("Item Code"),
            "fieldname": "item_code",
            "fieldtype": "Link",
            "options": "Item",
            "width": 150,
        },
        {
            "label": _("Item Name"),
            "fieldname": "item_name",
            "fieldtype": "Data",
            "width": 180,
        },
        {
            "label": _("Warehouse"),
            "fieldname": "warehouse",
            "fieldtype": "Link",
            "options": "Warehouse",
            "width": 180,
        },
        {
            "label": _("Available Qty"),
            "fieldname": "actual_qty",
            "fieldtype": "Float",
            "width": 120,
        },
        {
            "label": _("Threshold"),
            "fieldname": "threshold",
            "fieldtype": "Float",
            "width": 120,
        },
        {
            "label": _("Status"),
            "fieldname": "status",
            "fieldtype": "Data",
            "width": 120,
        },
    ]
    data = [
        {
            "alert": alert.alert,
            "item_code": alert.item_code,
            "item_name": alert.item_name,
            "warehouse": alert.warehouse,
            "actual_qty": alert.actual_qty,
            "threshold": alert.threshold,
            "status": _("Low Stock") if alert.is_low_stock else _("OK"),
        }
        for alert in alerts
    ]
    return columns, data
