from decimal import Decimal, InvalidOperation

import frappe
from frappe import _
from frappe.utils import cint, cstr, flt

from stockpilot.stock_management.api import (
    _check_stock_access,
    _get_company,
    _get_permitted_warehouses,
)


MOVEMENT_TYPES = {"Material Receipt", "Material Issue"}


def _parse_finite_number(value, label):
    try:
        number = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        frappe.throw(_("{0} must be a valid number.").format(label))
    if not number.is_finite():
        frappe.throw(_("{0} must be finite.").format(label))
    return flt(number)


def _validate_movement_inputs(movement_type, qty, rate=None):
    if movement_type not in MOVEMENT_TYPES:
        frappe.throw(_("Choose Material Receipt or Material Issue."))

    qty = _parse_finite_number(qty, _("Quantity"))
    if qty <= 0:
        frappe.throw(_("Quantity must be greater than zero."))

    if rate not in (None, ""):
        rate = _parse_finite_number(rate, _("Rate"))
        if rate < 0:
            frappe.throw(_("Rate cannot be negative."))
    if movement_type == "Material Receipt":
        if rate in (None, ""):
            frappe.throw(_("Enter a rate for a Material Receipt."))

    return qty, rate


@frappe.whitelist()
def get_stock_movements(company=None, start=0, page_length=50):
    _check_stock_access()
    company = _get_company(company)
    warehouses = set(_get_permitted_warehouses(company))
    movements = frappe.get_list(
        "Stock Entry",
        filters={
            "company": company,
            "purpose": ["in", ["Material Receipt", "Material Issue"]],
            "docstatus": ["!=", 2],
        },
        fields=[
            "name",
            "stock_entry_type",
            "purpose",
            "posting_date",
            "docstatus",
            "total_incoming_value",
            "total_outgoing_value",
        ],
        order_by="posting_date desc, modified desc",
        limit_start=max(0, cint(start)),
        limit_page_length=min(max(cint(page_length), 1), 100),
    )
    if not movements:
        return []

    warehouse_rows = frappe.get_all(
        "Stock Entry Detail",
        filters={
            "parent": ["in", [movement.name for movement in movements]],
            "parenttype": "Stock Entry",
        },
        fields=[
            "parent",
            "item_code",
            "item_name",
            "qty",
            "s_warehouse",
            "t_warehouse",
        ],
        limit_page_length=0,
    )
    visible = {movement.name: True for movement in movements}
    details_by_parent = {movement.name: [] for movement in movements}
    for row in warehouse_rows:
        row_warehouses = {row.s_warehouse, row.t_warehouse} - {None, ""}
        if (
            not row_warehouses
            or not row_warehouses.issubset(warehouses)
            or not frappe.has_permission("Item", ptype="read", doc=row.item_code)
        ):
            visible[row.parent] = False
            continue
        details_by_parent[row.parent].append(
            {
                "item_code": row.item_code,
                "item_name": row.item_name,
                "qty": flt(row.qty),
                "warehouse": row.t_warehouse or row.s_warehouse,
            }
        )

    visible_movements = []
    for movement in movements:
        movement_items = details_by_parent[movement.name]
        if visible[movement.name] and movement_items:
            movement["items"] = movement_items
            visible_movements.append(movement)
    return visible_movements


@frappe.whitelist()
def create_stock_movement(
    movement_type,
    item_code,
    qty,
    warehouse,
    rate=None,
    remarks=None,
    company=None,
):
    _check_stock_access()
    if not {"Stock Manager", "System Manager"}.intersection(frappe.get_roles()):
        frappe.throw(
            _("You need the Stock Manager or System Manager role to submit stock movements."),
            frappe.PermissionError,
        )

    qty, rate = _validate_movement_inputs(movement_type, qty, rate)
    company = _get_company(company)
    permitted_warehouses = _get_permitted_warehouses(company)
    if warehouse not in permitted_warehouses:
        frappe.throw(
            _("You do not have permission to post stock to or from Warehouse {0}.").format(
                warehouse
            ),
            frappe.PermissionError,
        )

    item_code = cstr(item_code).strip()
    if not item_code:
        frappe.throw(_("Select a product."))
    item = frappe.get_doc("Item", item_code)
    item.check_permission("read")
    if not item.is_stock_item or item.disabled:
        frappe.throw(_("Select an enabled stock Item."))

    entry_types = frappe.get_list(
        "Stock Entry Type",
        filters={"purpose": movement_type},
        fields=["name"],
        order_by="name asc",
        limit_page_length=1,
    )
    if not entry_types:
        frappe.throw(_("No Stock Entry Type is configured for {0}.").format(movement_type))
    if not frappe.has_permission("Stock Entry", ptype="create"):
        frappe.throw(_("You do not have permission to create Stock Entries."), frappe.PermissionError)
    if not frappe.has_permission("Stock Entry", ptype="submit"):
        frappe.throw(_("You do not have permission to submit Stock Entries."), frappe.PermissionError)

    stock_entry = frappe.new_doc("Stock Entry")
    stock_entry.stock_entry_type = entry_types[0].name
    stock_entry.company = company
    stock_entry.remarks = remarks

    row = {"item_code": item.name, "qty": qty}
    if movement_type == "Material Receipt":
        stock_entry.to_warehouse = warehouse
        row.update({"t_warehouse": warehouse, "basic_rate": rate})
    else:
        stock_entry.from_warehouse = warehouse
        row["s_warehouse"] = warehouse

    stock_entry.append("items", row)
    stock_entry.insert()
    stock_entry.submit()
    return {"name": stock_entry.name, "purpose": movement_type, "docstatus": stock_entry.docstatus}
