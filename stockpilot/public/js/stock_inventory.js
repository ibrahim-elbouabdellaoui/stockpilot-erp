frappe.pages["stockpilot-inventory"].on_page_load = function (wrapper) {
	const canManageCatalog =
		frappe.user.has_role("Item Manager") || frappe.user.has_role("System Manager");
	const canManageMovements =
		frappe.user.has_role("Stock Manager") || frappe.user.has_role("System Manager");
	const canViewStock =
		canManageMovements || frappe.user.has_role("Stock User");
	const page = frappe.ui.make_app_page({
		parent: wrapper,
		title: __("StockPilot Inventory"),
		single_column: true,
	});

	if (canViewStock) {
		page.add_inner_button(__("Dashboard"), () => frappe.set_route("stockpilot-dashboard"));
	}

	$(page.body).html(`
		<div class="stockpilot-workbench">
			<section class="stockpilot-panel">
				<div class="stockpilot-panel-heading">
					<h3>${__("Products")}</h3>
					<button class="btn btn-primary btn-sm" data-action="new-product">${__("Add Product")}</button>
				</div>
				<div class="stockpilot-toolbar">
					<input class="form-control" data-field="product-search" placeholder="${__("Search products")}">
					<select class="form-control" data-field="product-category">
						<option value="">${__("All Categories")}</option>
					</select>
					<select class="form-control" data-field="price-list">
						<option value="">${__("No Price List")}</option>
					</select>
				</div>
				<div class="text-muted" data-field="price-access"></div>
				<div data-field="products"></div>
			</section>

			<section class="stockpilot-panel">
				<div class="stockpilot-panel-heading">
					<h3>${__("Product Categories")}</h3>
					<button class="btn btn-primary btn-sm" data-action="new-category">${__("Add Category")}</button>
				</div>
				<div data-field="categories"></div>
			</section>

			<section class="stockpilot-panel stockpilot-stock-panel">
				<div class="stockpilot-panel-heading">
					<h3>${__("Stock Entries and Exits")}</h3>
					<button class="btn btn-primary btn-sm" data-action="new-movement">${__("Record Movement")}</button>
				</div>
				<div data-field="movements"></div>
			</section>
		</div>
	`);

	const $body = $(page.body);
	let company = frappe.defaults.get_user_default("Company");
	let activePriceList = "";
	let canViewPrices = false;
	let canManagePrices = false;
	$body.find('[data-action="new-product"], [data-action="new-category"]').toggle(canManageCatalog);
	$body.find('[data-action="new-movement"]').toggle(canManageMovements);
	$body.find(".stockpilot-stock-panel").toggle(canViewStock);

	function call(method, args, callback) {
		frappe.call({ method, args, callback: (response) => callback(response.message) });
	}

	function renderProducts(rows) {
		if (!rows.length) {
			$body.find('[data-field="products"]').text(__("No products found."));
			return;
		}

		const $table = $("<table>").addClass("table table-bordered");
		const $head = $("<tr>");
		const headers = [
			__("Item Code"),
			__("Product"),
			__("Category"),
			__("Stock UOM"),
			__("Status"),
		];
		if (activePriceList) {
			headers.push(__("Selling Price"));
		}
		if (canManageCatalog) {
			headers.push(__("Actions"));
		}
		headers.forEach((label) => $("<th>").text(label).appendTo($head));
		$("<thead>").append($head).appendTo($table);

		const $rows = $("<tbody>");
		rows.forEach((product) => {
			const $row = $("<tr>");
			[
				product.item_code,
				product.item_name,
				product.item_group,
				product.stock_uom,
				product.disabled ? __("Disabled") : __("Enabled"),
			].forEach((value) => $("<td>").text(value).appendTo($row));
			if (activePriceList) {
				const price =
					product.price_list_rate == null
						? __("Not set")
						: `${product.price_currency || ""} ${product.price_list_rate}`;
				$("<td>").text(price).appendTo($row);
			}

			if (canManageCatalog) {
				const $edit = $("<button>")
					.addClass("btn btn-default btn-xs")
					.text(__("Edit"))
					.on("click", () => openProductDialog(product));
				$("<td>").append($edit).appendTo($row);
			}
			$rows.append($row);
		});
		$table.append($rows);
		$body.find('[data-field="products"]').empty().append($table);
	}

	function refreshProducts() {
		call(
			"stockpilot.stock_management.catalog.get_products",
			{
				search: $body.find('[data-field="product-search"]').val(),
				item_group: $body.find('[data-field="product-category"]').val(),
				price_list: canViewPrices ? activePriceList : "",
			},
			renderProducts
		);
	}

	function refreshCategories() {
		call("stockpilot.stock_management.catalog.get_categories", {}, (rows) => {
			const $categoryFilter = $body.find('[data-field="product-category"]');
			$categoryFilter.find("option:not(:first)").remove();
			rows.forEach((category) => {
				if (!category.is_group) {
					$("<option>").val(category.name).text(category.item_group_name).appendTo($categoryFilter);
				}
			});

			if (!rows.length) {
				$body.find('[data-field="categories"]').text(__("No categories found."));
				return;
			}

			const $list = $("<ul>").addClass("list-group");
			rows.forEach((category) => {
				const indent = category.is_group ? "" : "— ";
				$("<li>")
					.addClass("list-group-item")
					.text(`${indent}${category.item_group_name} (${category.parent_item_group})`)
					.appendTo($list);
			});
			$body.find('[data-field="categories"]').empty().append($list);
			refreshProducts();
		});
	}

	function refreshMovements() {
		call("stockpilot.stock_management.stock_movements.get_stock_movements", { company }, (rows) => {
			if (!rows.length) {
				$body.find('[data-field="movements"]').text(__("No stock movements found."));
				return;
			}

			const $table = $("<table>").addClass("table table-bordered");
			const $head = $("<tr>");
			[
				__("Reference"),
				__("Type"),
				__("Date"),
				__("Status"),
				__("Items"),
				__("Value"),
			].forEach((label) => $("<th>").text(label).appendTo($head));
			$("<thead>").append($head).appendTo($table);

			const $rows = $("<tbody>");
			rows.forEach((movement) => {
				const status = movement.docstatus === 1 ? __("Submitted") : __("Draft");
				const value =
					movement.purpose === "Material Receipt"
						? movement.total_incoming_value
						: movement.total_outgoing_value;
				const $row = $("<tr>");
				[
					movement.name,
					movement.purpose,
					movement.posting_date,
					status,
					movement.items
						.map(
							(item) =>
								`${item.item_name} (${item.item_code}): ${item.qty} @ ${item.warehouse}`
						)
						.join("; "),
					value,
				].forEach((item) => $("<td>").text(item).appendTo($row));
				$rows.append($row);
			});
			$table.append($rows);
			$body.find('[data-field="movements"]').empty().append($table);
		});
	}

	function loadPriceLists() {
		call("stockpilot.stock_management.catalog.get_sales_price_lists", {}, (priceLists) => {
			const $select = $body.find('[data-field="price-list"]');
			canViewPrices = priceLists.can_view_prices;
			canManagePrices = priceLists.can_manage_prices;
			priceLists.price_lists.forEach((priceList) => {
				$("<option>")
					.val(priceList.name)
					.text(`${priceList.name} (${priceList.currency})`)
					.appendTo($select);
			});
			const defaultPriceList = frappe.defaults.get_user_default("selling_price_list");
			if (
				defaultPriceList &&
				priceLists.price_lists.some((list) => list.name === defaultPriceList)
			) {
				$select.val(defaultPriceList);
			}
			$select.toggle(canViewPrices);
			const priceAccessMessage = !canViewPrices
				? __("Selling prices require Item Price and Price List read access.")
				: !canManagePrices
					? __("You can view prices, but need Item Price write access to change them.")
					: "";
			$body.find('[data-field="price-access"]').text(priceAccessMessage);
			activePriceList = $select.val() || "";
			refreshProducts();
		});
	}

	function openProductDialog(product = {}) {
		const isEditing = Boolean(product.item_code);
		const fields = [
			{
				fieldname: "item_code",
				fieldtype: "Data",
				label: __("Item Code"),
				reqd: 1,
				read_only: isEditing,
				default: product.item_code || "",
			},
			{
				fieldname: "item_name",
				fieldtype: "Data",
				label: __("Product Name"),
				reqd: 1,
				default: product.item_name || "",
			},
			{
				fieldname: "item_group",
				fieldtype: "Link",
				label: __("Category"),
				options: "Item Group",
				reqd: 1,
				default: product.item_group || "",
				get_query: () => ({ filters: { is_group: 0 } }),
			},
			{
				fieldname: "stock_uom",
				fieldtype: "Link",
				label: __("Stock UOM"),
				options: "UOM",
				reqd: 1,
				default: product.stock_uom || "",
			},
			{
				fieldname: "description",
				fieldtype: "Small Text",
				label: __("Description"),
				default: product.description || "",
			},
			{
				fieldname: "disabled",
				fieldtype: "Check",
				label: __("Disabled"),
				default: product.disabled || 0,
			},
		];
		if (canManagePrices && canViewPrices) {
			fields.push(
				{ fieldtype: "Section Break", label: __("Selling Price (Optional)") },
				{
					fieldname: "price_list",
					fieldtype: "Link",
					label: __("Selling Price List"),
					options: "Price List",
					default: activePriceList,
					read_only: Boolean(activePriceList),
					get_query: () => ({ filters: { selling: 1, enabled: 1 } }),
				},
				{
					fieldname: "price_list_rate",
					fieldtype: "Float",
					label: __("Price"),
					default: product.price_list_rate == null ? "" : product.price_list_rate,
					description: __("Leave blank to keep the current price unchanged."),
				}
			);
		}

		const dialog = new frappe.ui.Dialog({
			title: isEditing ? __("Edit Product") : __("Add Product"),
			fields,
			primary_action_label: __("Save"),
			primary_action: (values) => {
				call("stockpilot.stock_management.catalog.save_product", values, (itemCode) => {
					dialog.hide();
					frappe.show_alert({ message: __("Product {0} saved.", [itemCode]), indicator: "green" });
					refreshProducts();
				});
			},
		});
		dialog.show();
	}

	function openCategoryDialog() {
		const dialog = new frappe.ui.Dialog({
			title: __("Add Product Category"),
			fields: [
				{
					fieldname: "category_name",
					fieldtype: "Data",
					label: __("Category Name"),
					reqd: 1,
				},
				{
					fieldname: "parent_item_group",
					fieldtype: "Link",
					label: __("Parent Category"),
					options: "Item Group",
					reqd: 1,
					default: "All Item Groups",
					get_query: () => ({ filters: { is_group: 1 } }),
				},
			],
			primary_action_label: __("Create"),
			primary_action: (values) => {
				call("stockpilot.stock_management.catalog.create_category", values, (name) => {
					dialog.hide();
					frappe.show_alert({ message: __("Category {0} created.", [name]), indicator: "green" });
					refreshCategories();
				});
			},
		});
		dialog.show();
	}

	function openMovementDialog() {
		const dialog = new frappe.ui.Dialog({
			title: __("Record Stock Movement"),
			fields: [
				{
					fieldname: "movement_type",
					fieldtype: "Select",
					label: __("Movement"),
					options: ["Material Receipt", "Material Issue"],
					default: "Material Receipt",
					reqd: 1,
				},
				{
					fieldname: "item_code",
					fieldtype: "Link",
					label: __("Product"),
					options: "Item",
					reqd: 1,
					get_query: () => ({ filters: { is_stock_item: 1, disabled: 0 } }),
				},
				{
					fieldname: "qty",
					fieldtype: "Float",
					label: __("Quantity"),
					reqd: 1,
					default: 1,
				},
				{
					fieldname: "warehouse",
					fieldtype: "Link",
					label: __("Warehouse"),
					options: "Warehouse",
					reqd: 1,
					get_query: () => ({
						filters: { company, is_group: 0 },
					}),
				},
				{
					fieldname: "rate",
					fieldtype: "Float",
					label: __("Receipt Rate"),
					depends_on: "eval:doc.movement_type == 'Material Receipt'",
					mandatory_depends_on: "eval:doc.movement_type == 'Material Receipt'",
				},
				{
					fieldname: "remarks",
					fieldtype: "Small Text",
					label: __("Remarks"),
				},
			],
			primary_action_label: __("Submit Movement"),
			primary_action: (values) => {
				const description = __("Submit a {0} of {1} {2} in {3}?", [
					values.movement_type,
					values.qty,
					values.item_code,
					values.warehouse,
				]);
				frappe.confirm(description, () => {
					call(
						"stockpilot.stock_management.stock_movements.create_stock_movement",
						{ ...values, company },
						(result) => {
							dialog.hide();
							frappe.show_alert({
								message: __("Submitted Stock Entry {0}.", [result.name]),
								indicator: "green",
							});
							refreshMovements();
						}
					);
				});
			},
		});
		dialog.show();
	}

	$body.on("click", '[data-action="new-product"]', () => openProductDialog());
	$body.on("click", '[data-action="new-category"]', openCategoryDialog);
	$body.on("click", '[data-action="new-movement"]', openMovementDialog);
	$body.find('[data-field="product-search"]').on("input", frappe.utils.debounce(refreshProducts, 300));
	$body.find('[data-field="product-category"]').on("change", refreshProducts);
	$body.find('[data-field="price-list"]').on("change", (event) => {
		activePriceList = $(event.currentTarget).val() || "";
		refreshProducts();
	});

	if (canViewStock) {
		call("stockpilot.stock_management.api.get_inventory_summary", {}, (summary) => {
			company = summary.company;
			refreshMovements();
		});
	}
	refreshCategories();
	loadPriceLists();
};
