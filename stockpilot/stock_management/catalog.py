from decimal import Decimal, InvalidOperation

import frappe
from frappe import _
from frappe.utils import cint, cstr, flt, getdate, nowdate

MANAGER_ROLES = {"Item Manager", "System Manager"}
CATALOG_ROLES = {
    "Item Manager",
    "Stock User",
    "Stock Manager",
    "System Manager",
    "Sales User",
    "Sales Master Manager",
    "Purchase User",
    "Purchase Master Manager",
}


def _check_catalog_access():
    if not CATALOG_ROLES.intersection(frappe.get_roles()):
        frappe.throw(
            _("You need an Item Manager or Stock role to use the product catalog."),
            frappe.PermissionError,
        )


def _check_manager_access():
    _check_catalog_access()
    if not MANAGER_ROLES.intersection(frappe.get_roles()):
        frappe.throw(
            _("You need the Item Manager or System Manager role to change products and categories."),
            frappe.PermissionError,
        )


def _parse_non_negative_rate(value):
    try:
        rate = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        frappe.throw(_("Selling Price must be a valid number."))
    if not rate.is_finite() or rate < 0:
        frappe.throw(_("Selling Price must be a finite, non-negative number."))
    return flt(rate)


@frappe.whitelist()
def get_categories():
    _check_catalog_access()
    return frappe.get_list(
        "Item Group",
        filters={"name": ["!=", "All Item Groups"]},
        fields=["name", "item_group_name", "parent_item_group", "is_group"],
        order_by="lft asc",
        limit_page_length=0,
    )


@frappe.whitelist()
def get_sales_price_lists():
    _check_catalog_access()
    can_view_prices = frappe.has_permission("Price List", ptype="read") and frappe.has_permission(
        "Item Price", ptype="read"
    )
    can_manage_prices = frappe.has_permission(
        "Item Price", ptype="create"
    ) or frappe.has_permission("Item Price", ptype="write")
    price_lists = (
        frappe.get_list(
            "Price List",
            filters={"selling": 1, "enabled": 1},
            fields=["name", "currency"],
            order_by="name asc",
            limit_page_length=0,
        )
        if can_view_prices
        else []
    )
    return {
        "price_lists": price_lists,
        "can_view_prices": can_view_prices,
        "can_manage_prices": can_manage_prices,
    }


@frappe.whitelist()
def get_products(search=None, item_group=None, price_list=None, start=0, page_length=50):
    _check_catalog_access()
    search = cstr(search).strip()
    filters = {"is_stock_item": 1}
    if item_group:
        filters["item_group"] = item_group

    or_filters = None
    if search:
        search_term = f"%{search}%"
        or_filters = [
            {"item_code": ["like", search_term]},
            {"item_name": ["like", search_term]},
        ]

    products = frappe.get_list(
        "Item",
        filters=filters,
        or_filters=or_filters,
        fields=["item_code", "item_name", "item_group", "stock_uom", "disabled", "description"],
        order_by="item_name asc",
        limit_start=max(0, cint(start)),
        limit_page_length=min(max(cint(page_length), 1), 100),
    )

    if not products or not price_list:
        return products
    if not frappe.has_permission("Item Price", ptype="read") or not frappe.has_permission(
        "Price List", ptype="read", doc=price_list
    ):
        frappe.throw(_("You do not have permission to view Item Prices."), frappe.PermissionError)

    price_list_doc = frappe.db.get_value(
        "Price List",
        price_list,
        ["selling", "enabled", "currency"],
        as_dict=True,
    )
    if not price_list_doc or not price_list_doc.selling or not price_list_doc.enabled:
        frappe.throw(_("Select an enabled selling Price List."))

    product_by_code = {product.item_code: product for product in products}
    price_rows = frappe.get_list(
        "Item Price",
        filters={
            "item_code": ["in", list(product_by_code)],
            "price_list": price_list,
            "selling": 1,
        },
        fields=["item_code", "price_list_rate", "currency", "uom", "valid_upto", "customer", "supplier", "batch_no"],
        order_by="valid_from desc, modified desc",
        limit_page_length=0,
    )
    for price in price_rows:
        product = product_by_code[price.item_code]
        if price.valid_from and getdate(price.valid_from) > getdate(nowdate()):
            continue
        if (
            price.valid_upto
            and getdate(price.valid_upto) < getdate(nowdate())
        ) or price.customer or price.supplier or price.batch_no:
            continue
        if price.uom and price.uom != product.stock_uom:
            continue
        if product.get("price_list_rate") is None:
            product.price_list_rate = flt(price.price_list_rate)
            product.price_currency = price.currency

    return products


@frappe.whitelist()
def create_category(category_name, parent_item_group):
    _check_manager_access()

    category_name = cstr(category_name).strip()
    if not category_name:
        frappe.throw(_("Category Name is required."))
    if not parent_item_group:
        frappe.throw(_("Select a parent Item Group."))

    parent = frappe.get_doc("Item Group", parent_item_group)
    parent.check_permission("read")
    if not parent.is_group:
        frappe.throw(_("Select a parent Item Group that can contain categories."))
    if not frappe.has_permission("Item Group", ptype="create"):
        frappe.throw(_("You do not have permission to create Item Groups."), frappe.PermissionError)

    category = frappe.get_doc(
        {
            "doctype": "Item Group",
            "item_group_name": category_name,
            "parent_item_group": parent_item_group,
            "is_group": 0,
        }
    )
    category.insert()
    return category.name


def _validate_price_list(price_list):
    if not price_list:
        frappe.throw(_("Select a selling Price List when entering a price."))
    if not frappe.has_permission("Price List", ptype="read", doc=price_list):
        frappe.throw(_("You do not have permission to view Price List {0}.").format(price_list))
    price_list_doc = frappe.db.get_value(
        "Price List",
        price_list,
        ["selling", "enabled"],
        as_dict=True,
    )
    if not price_list_doc or not price_list_doc.selling or not price_list_doc.enabled:
        frappe.throw(_("Select an enabled selling Price List."))


def _save_item_price(item_code, stock_uom, price_list, price_list_rate):
    filters = {
        "item_code": item_code,
        "price_list": price_list,
        "uom": stock_uom,
        "valid_from": nowdate(),
    }
    candidates = frappe.get_list(
        "Item Price",
        filters=filters,
        fields=["name", "customer", "supplier", "batch_no"],
        order_by="modified desc",
        limit_page_length=0,
    )
    price_doc = next(
        (
            frappe.get_doc("Item Price", candidate.name)
            for candidate in candidates
            if not candidate.customer and not candidate.supplier and not candidate.batch_no
        ),
        None,
    )

    if price_doc:
        price_doc.check_permission("write")
    else:
        if not frappe.has_permission("Item Price", ptype="create"):
            frappe.throw(_("You do not have permission to create Item Prices."), frappe.PermissionError)
        price_doc = frappe.new_doc("Item Price")
        price_doc.item_code = item_code
        price_doc.price_list = price_list
        price_doc.uom = stock_uom

    price_doc.price_list_rate = price_list_rate
    if price_doc.is_new():
        price_doc.insert()
    else:
        price_doc.save()


@frappe.whitelist()
def save_product(
    item_code,
    item_name,
    item_group,
    stock_uom,
    description=None,
    disabled=0,
    price_list=None,
    price_list_rate=None,
):
    _check_manager_access()

    item_code = cstr(item_code).strip()
    item_name = cstr(item_name).strip()
    if not item_code or not item_name:
        frappe.throw(_("Item Code and Item Name are required."))
    if not item_group or not stock_uom:
        frappe.throw(_("Select a Category and Stock UOM."))

    if not frappe.has_permission("Item Group", ptype="read", doc=item_group):
        frappe.throw(_("You do not have permission to view Item Group {0}.").format(item_group))
    group = frappe.db.get_value("Item Group", item_group, "is_group")
    if group is None:
        frappe.throw(_("Select a valid Item Group."))
    if group:
        frappe.throw(_("Select a leaf Item Group for the product."))
    if not frappe.db.exists("UOM", stock_uom):
        frappe.throw(_("Select a valid Unit of Measure."))

    rate = None
    if price_list_rate not in (None, ""):
        rate = _parse_non_negative_rate(price_list_rate)
        _validate_price_list(price_list)
    if frappe.db.exists("Item", item_code):
        item = frappe.get_doc("Item", item_code)
        item.check_permission("write")
    else:
        if not frappe.has_permission("Item", ptype="create"):
            frappe.throw(_("You do not have permission to create Items."), frappe.PermissionError)
        item = frappe.new_doc("Item")
        item.item_code = item_code

    item.item_name = item_name
    item.item_group = item_group
    item.stock_uom = stock_uom
    item.description = description
    item.disabled = cint(disabled)
    item.is_stock_item = 1

    if item.is_new():
        item.insert()
    else:
        item.save()

    if rate is not None:
        _save_item_price(item.name, stock_uom, price_list, rate)

    return item.name
