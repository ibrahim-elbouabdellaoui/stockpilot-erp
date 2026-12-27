import frappe
from frappe import _
from frappe.utils import flt


STOCK_ROLES = {"Stock User", "Stock Manager", "System Manager"}


def _check_stock_access():
    if not STOCK_ROLES.intersection(frappe.get_roles()):
        frappe.throw(
            _("You need a Stock User, Stock Manager, or System Manager role."),
            frappe.PermissionError,
        )


def _get_company(company=None):
    company = company or frappe.defaults.get_user_default("Company")
    if not company:
        frappe.throw(_("Set a default Company in your user settings to view StockPilot."))
    if not frappe.db.exists("Company", company):
        frappe.throw(_("Company {0} does not exist.").format(company))
    if not frappe.has_permission("Company", ptype="read", doc=company):
        frappe.throw(_("You do not have permission to view Company {0}.").format(company))
    return company


def _get_permitted_warehouses(company):
    warehouses = frappe.get_list(
        "Warehouse",
        filters={"company": company, "is_group": 0},
        pluck="name",
    )
    if not warehouses:
        frappe.throw(
            _("You do not have permission to view any leaf Warehouses in Company {0}.").format(
                company
            ),
            frappe.PermissionError,
        )
    return warehouses


def _get_permitted_item_codes():
    return frappe.get_list(
        "Item",
        pluck="name",
        limit_page_length=0,
    )


def _get_stock_alerts(company, low_stock_only=False):
    warehouses = _get_permitted_warehouses(company)
    item_codes = _get_permitted_item_codes()
    if not item_codes:
        return []
    low_stock_filter = (
        "AND COALESCE(bin.actual_qty, 0) <= alert.threshold"
        if low_stock_only
        else ""
    )
    return frappe.db.sql(
        f"""
        SELECT
            alert.name AS alert,
            item.name AS item_code,
            item.item_name,
            warehouse.company AS company,
            warehouse.name AS warehouse,
            COALESCE(bin.actual_qty, 0) AS actual_qty,
            alert.threshold,
            CASE
                WHEN COALESCE(bin.actual_qty, 0) <= alert.threshold THEN 1
                ELSE 0
            END AS is_low_stock
        FROM `tabStock Alert` AS alert
        INNER JOIN `tabItem` AS item ON item.name = alert.item
        INNER JOIN `tabWarehouse` AS warehouse ON warehouse.name = alert.warehouse
        LEFT JOIN `tabBin` AS bin
            ON bin.item_code = alert.item AND bin.warehouse = alert.warehouse
        WHERE alert.enabled = 1
            AND item.disabled = 0
            AND warehouse.company = %(company)s
            AND warehouse.name IN %(warehouses)s
            AND item.name IN %(item_codes)s
            {low_stock_filter}
        ORDER BY warehouse.name, item.item_name
        """,
        {
            "company": company,
            "warehouses": tuple(warehouses),
            "item_codes": tuple(item_codes),
        },
        as_dict=True,
    )


def _get_low_stock_items(company):
    return _get_stock_alerts(company, low_stock_only=True)


@frappe.whitelist()
def get_low_stock_items(company=None):
    _check_stock_access()
    company = _get_company(company)
    return _get_low_stock_items(company)


@frappe.whitelist()
def get_stock_alerts(company=None):
    _check_stock_access()
    company = _get_company(company)
    return _get_stock_alerts(company)


@frappe.whitelist()
def get_inventory_summary(company=None):
    _check_stock_access()
    company = _get_company(company)
    warehouses = _get_permitted_warehouses(company)
    item_codes = _get_permitted_item_codes()

    stock_value = 0
    if item_codes:
        stock_value = frappe.db.sql(
            """
            SELECT COALESCE(SUM(bin.stock_value), 0)
            FROM `tabBin` AS bin
            INNER JOIN `tabWarehouse` AS warehouse ON warehouse.name = bin.warehouse
            WHERE warehouse.company = %(company)s
                AND warehouse.name IN %(warehouses)s
                AND bin.item_code IN %(item_codes)s
            """,
            {
                "company": company,
                "warehouses": tuple(warehouses),
                "item_codes": tuple(item_codes),
            },
        )[0][0]
    stock_items = frappe.get_list(
        "Item",
        filters={"name": ["in", item_codes], "is_stock_item": 1, "disabled": 0},
        pluck="name",
        limit_page_length=0,
    ) if item_codes else []
    stock_alerts = _get_stock_alerts(company)

    return {
        "company": company,
        "currency": frappe.db.get_value("Company", company, "default_currency"),
        "stock_item_count": len(stock_items),
        "stock_value": flt(stock_value),
        "stock_alert_count": len(stock_alerts),
        "low_stock_count": sum(bool(alert.is_low_stock) for alert in stock_alerts),
    }
