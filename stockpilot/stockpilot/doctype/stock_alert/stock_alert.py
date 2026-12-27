import math

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt


class StockAlert(Document):
    def validate(self):
        threshold = flt(self.threshold)
        if not math.isfinite(threshold) or threshold < 0:
            frappe.throw(_("Low Stock Threshold must be a finite, non-negative number."))

        if not self.item or not self.warehouse:
            frappe.throw(_("Select both an Item and a Warehouse."))
        if not frappe.has_permission("Item", ptype="read", doc=self.item):
            frappe.throw(_("You do not have permission to view Item {0}.").format(self.item))

        item = frappe.db.get_value(
            "Item",
            self.item,
            ["is_stock_item", "disabled"],
            as_dict=True,
        )
        if not item:
            frappe.throw(_("Item {0} does not exist.").format(self.item))
        if not item.is_stock_item:
            frappe.throw(_("Item {0} is not configured as a stock item.").format(self.item))
        if item.disabled:
            frappe.throw(_("Disabled items cannot have stock alerts."))

        if not frappe.has_permission("Warehouse", ptype="read", doc=self.warehouse):
            frappe.throw(
                _("You do not have permission to view Warehouse {0}.").format(self.warehouse)
            )
        is_group = frappe.db.get_value("Warehouse", self.warehouse, "is_group")
        if is_group is None:
            frappe.throw(_("Warehouse {0} does not exist.").format(self.warehouse))
        if is_group:
            frappe.throw(_("Select a leaf Warehouse, not a warehouse group."))

        filters = {"item": self.item, "warehouse": self.warehouse}
        if self.name:
            filters["name"] = ["!=", self.name]
        if frappe.db.exists("Stock Alert", filters):
            frappe.throw(
                _("A stock alert already exists for {0} in {1}.").format(
                    self.item, self.warehouse
                )
            )