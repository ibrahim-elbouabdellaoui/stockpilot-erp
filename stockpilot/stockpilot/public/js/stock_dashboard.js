frappe.pages["stockpilot-dashboard"].on_page_load = function (wrapper) {
	const page = frappe.ui.make_app_page({
		parent: wrapper,
		title: __("StockPilot Dashboard"),
		single_column: true,
	});

	page.add_inner_button(__("Items"), () => frappe.set_route("List", "Item"));
	page.add_inner_button(__("Manage Inventory"), () => frappe.set_route("stockpilot-inventory"));
	page.add_inner_button(__("Item Groups"), () => frappe.set_route("List", "Item Group"));
	page.add_inner_button(__("Warehouses"), () => frappe.set_route("List", "Warehouse"));
	page.add_inner_button(__("Stock Entries"), () => frappe.set_route("List", "Stock Entry"));
	page.add_inner_button(__("Stock Alerts"), () => frappe.set_route("List", "Stock Alert"));
	page.add_inner_button(__("Stock Balance"), () =>
		frappe.set_route("query-report", "Stock Balance")
	);

	$(page.body).html(`
		<div class="stockpilot-dashboard">
			<div class="stockpilot-summary">
				<div class="stockpilot-card">
					<div class="stockpilot-card-label">${__("Stock Items")}</div>
					<div class="stockpilot-card-value" data-field="stock-item-count">—</div>
				</div>
				<div class="stockpilot-card">
					<div class="stockpilot-card-label">${__("Stock Value")}</div>
					<div class="stockpilot-card-value" data-field="stock-value">—</div>
				</div>
				<div class="stockpilot-card">
					<div class="stockpilot-card-label">${__("Low-Stock Alerts")}</div>
					<div class="stockpilot-card-value" data-field="low-stock-count">—</div>
				</div>
			</div>
			<h3>${__("Items at or below threshold")}</h3>
			<div class="stockpilot-alerts"></div>
		</div>
	`);

	const $body = $(page.body);
	frappe.call({
		method: "stockpilot.stock_management.api.get_inventory_summary",
		callback: (response) => {
			const summary = response.message;
			$body.find('[data-field="stock-item-count"]').text(summary.stock_item_count);
			$body
				.find('[data-field="stock-value"]')
				.text(
					new Intl.NumberFormat(undefined, {
						style: "currency",
						currency: summary.currency,
					}).format(summary.stock_value)
				);
			$body.find('[data-field="low-stock-count"]').text(summary.low_stock_count);
		},
	});

	frappe.call({
		method: "stockpilot.stock_management.api.get_low_stock_items",
		callback: (response) => {
			const items = response.message || [];
			if (!items.length) {
				$body.find(".stockpilot-alerts").text(__("No low-stock alerts."));
				return;
			}

			const $table = $("<table>").addClass("table table-bordered");
			const $head = $("<tr>");
			[__("Item"), __("Warehouse"), __("Available Qty"), __("Threshold")].forEach(
				(label) => $("<th>").text(label).appendTo($head)
			);
			$("<thead>").append($head).appendTo($table);

			const $rows = $("<tbody>");
			items.forEach((item) => {
				const $row = $("<tr>");
				[
					`${item.item_name} (${item.item_code})`,
					item.warehouse,
					item.actual_qty,
					item.threshold,
				].forEach((value) => $("<td>").text(value).appendTo($row));
				$rows.append($row);
			});
			$table.append($rows);
			$body.find(".stockpilot-alerts").empty().append($table);
		},
	});
};