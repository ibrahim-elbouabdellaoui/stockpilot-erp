const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const test = require("node:test");
const vm = require("node:vm");

class Element {
	constructor(tag, attributes = {}) {
		this.tag = tag;
		this.attributes = attributes;
		this.children = [];
		this.handlers = {};
		this.textContent = "";
		this.value = "";
		this.visible = true;
	}

	set html(value) {
		this.children = [];
		for (const match of value.matchAll(/<([a-z][\w-]*)([^>]*)>/gi)) {
			const attributes = {};
			for (const attribute of match[2].matchAll(/([\w-]+)="([^"]*)"/g)) {
				attributes[attribute[1]] = attribute[2];
			}
			this.children.push(new Element(match[1], attributes));
		}
	}

	find(selector) {
		const selectors = selector.split(",").map((part) => part.trim());
		const found = [];
		const visit = (node) => {
			for (const child of node.children) {
				if (selectors.some((part) => matches(child, part))) {
					found.push(child);
				}
				visit(child);
			}
		};
		visit(this);
		return new Collection(found);
	}
}

function matches(element, selector) {
	if (selector.startsWith(".")) {
		return (element.attributes.class || "").split(/\s+/).includes(selector.slice(1));
	}
	const attribute = selector.match(/^\[([^\]]+)\]$/);
	if (attribute) {
		const [, name, value] = attribute[1].match(/^([^=]+)="([^"]*)"$/) || [];
		return name && element.attributes[name] === value;
	}
	return false;
}

class Collection {
	constructor(elements) {
		this.elements = elements;
	}

	find(selector) {
		return new Collection(this.elements.flatMap((element) => element.find(selector).elements));
	}

	html(value) {
		if (value === undefined) {
			return this.elements[0]?.html;
		}
		this.elements.forEach((element) => {
			element.html = value;
		});
		return this;
	}

	text(value) {
		if (value === undefined) {
			return this.elements[0]?.textContent;
		}
		this.elements.forEach((element) => {
			element.textContent = value == null ? "" : String(value);
		});
		return this;
	}

	addClass(className) {
		this.elements.forEach((element) => {
			const classes = new Set((element.attributes.class || "").split(/\s+/).filter(Boolean));
			classes.add(className);
			element.attributes.class = [...classes].join(" ");
		});
		return this;
	}

	append(content) {
		const children = content instanceof Collection ? content.elements : [content];
		this.elements.forEach((element) => {
			children.forEach((child) => element.children.push(child));
		});
		return this;
	}

	appendTo(target) {
		target.append(this);
		return this;
	}

	empty() {
		this.elements.forEach((element) => {
			element.children = [];
			element.textContent = "";
		});
		return this;
	}

	toggle(visible) {
		this.elements.forEach((element) => {
			element.visible = Boolean(visible);
		});
		return this;
	}

	on(event, selector, handler) {
		const callback = typeof selector === "function" ? selector : handler;
		this.elements.forEach((element) => {
			element.handlers[event] = callback;
		});
		return this;
	}

	val(value) {
		if (value === undefined) {
			return this.elements[0]?.value || "";
		}
		this.elements.forEach((element) => {
			element.value = value;
		});
		return this;
	}
}

function createJQuery() {
	return (value) => {
		if (value instanceof Collection) {
			return value;
		}
		if (value instanceof Element) {
			return new Collection([value]);
		}
		if (typeof value === "string" && value.startsWith("<")) {
			return new Collection([new Element(value.match(/^<([\w-]+)/)[1])]);
		}
		throw new Error(`Unsupported test selector: ${value}`);
	};
}

function loadPage(scriptPath, roles = []) {
	const calls = [];
	const routes = [];
	const messages = [];
	let page;
	const frappe = {
		pages: {
			"stockpilot-dashboard": {},
			"stockpilot-inventory": {},
		},
		calls,
		routes,
		messages,
		user: { has_role: (role) => roles.includes(role) },
		defaults: { get_user_default: () => "EB" },
		utils: { debounce: (callback) => callback },
		ui: {
			make_app_page: () => {
				page = {
					body: new Element("body"),
					buttons: [],
					add_inner_button(label, callback) {
						this.buttons.push({ label, callback });
					},
				};
				return page;
			},
		},
		call: (options) => calls.push(options),
		set_route: (...args) => routes.push(args),
		msgprint: (message) => messages.push(message),
	};
	const context = {
		frappe,
		$: createJQuery(),
		__: (message) => message,
		console,
	};
	const source = fs.readFileSync(path.join(__dirname, "..", "public", "js", scriptPath), "utf8");
	vm.runInNewContext(source, context, { filename: scriptPath });
	frappe.pages[`stockpilot-${scriptPath.includes("dashboard") ? "dashboard" : "inventory"}`]
		.on_page_load({});
	return { frappe, page };
}

test("dashboard renders summary, alert status, and report navigation", () => {
	const { frappe, page } = loadPage("stock_dashboard.js");
	assert.deepEqual(
		frappe.calls.map((call) => call.method),
		[
			"stockpilot.stock_management.api.get_inventory_summary",
			"stockpilot.stock_management.api.get_stock_alerts",
		]
	);
	frappe.calls[0].callback({
		message: {
			stock_item_count: 7,
			stock_value: 125.5,
			stock_alert_count: 2,
			low_stock_count: 1,
			currency: "USD",
		},
	});
	frappe.calls[1].callback({
		message: [
			{
				item_name: "<Widget>",
				item_code: "W-1",
				warehouse: "Stores - EB",
				actual_qty: 1,
				threshold: 2,
				is_low_stock: 1,
			},
			{
				item_name: "Bolt",
				item_code: "B-1",
				warehouse: "Stores - EB",
				actual_qty: 8,
				threshold: 2,
				is_low_stock: 0,
			},
		],
	});

	assert.equal(page.body.find('[data-field="stock-item-count"]').text(), "7");
	assert.equal(page.body.find('[data-field="stock-alert-count"]').text(), "2");
	assert.equal(page.body.find('[data-field="low-stock-count"]').text(), "1");
	const table = page.body.find(".stockpilot-alerts").elements[0].children[0];
	const rows = table.children.find((element) => element.tag === "tbody").children;
	assert.equal(rows.length, 2);
	assert.equal(rows[0].children[0].textContent, "<Widget> (W-1)");
	assert.equal(rows[0].children[4].textContent, "Low Stock");
	assert.equal(rows[1].children[4].textContent, "OK");
	page.buttons.find((button) => button.label === "Stock Alert Report").callback();
	assert.deepEqual(frappe.routes, [["query-report", "StockPilot Stock Alerts"]]);
});

test("dashboard reports invalid summary and malformed alert data", () => {
	const { frappe, page } = loadPage("stock_dashboard.js");
	frappe.calls[0].callback({
		message: {
			stock_item_count: 7,
			stock_value: 125.5,
			stock_alert_count: 2,
			low_stock_count: 1,
			currency: "not-a-currency",
		},
	});
	frappe.calls[1].callback({ message: null });

	assert.equal(
		page.body.find('[data-field="stock-value"]').text(),
		"Unable to format the company stock value."
	);
	assert.equal(
		page.body.find(".stockpilot-alerts").text(),
		"Unable to load stock alert rules."
	);
	assert.equal(frappe.messages.length, 2);
});

test("inventory actions are shown only for roles that can use them", () => {
	const stockUser = loadPage("stock_inventory.js", ["Stock User"]);
	assert.equal(stockUser.page.body.find(".stockpilot-stock-panel").elements[0].visible, true);
	assert.equal(
		stockUser.page.body.find('[data-action="new-product"]').elements[0].visible,
		false
	);
	assert.equal(
		stockUser.page.body.find('[data-action="new-movement"]').elements[0].visible,
		false
	);
	assert.ok(stockUser.page.buttons.some((button) => button.label === "Dashboard"));
	assert.ok(
		stockUser.frappe.calls.some(
			(call) => call.method === "stockpilot.stock_management.api.get_inventory_summary"
		)
	);

	const itemManager = loadPage("stock_inventory.js", ["Item Manager"]);
	assert.equal(
		itemManager.page.body.find('[data-action="new-product"]').elements[0].visible,
		true
	);
	assert.equal(
		itemManager.page.body.find('[data-action="new-movement"]').elements[0].visible,
		false
	);
	assert.equal(itemManager.page.body.find(".stockpilot-stock-panel").elements[0].visible, false);

	const stockManager = loadPage("stock_inventory.js", ["Stock Manager"]);
	assert.equal(
		stockManager.page.body.find('[data-action="new-movement"]').elements[0].visible,
		true
	);
	assert.equal(
		stockManager.page.body.find('[data-action="new-product"]').elements[0].visible,
		false
	);
});
