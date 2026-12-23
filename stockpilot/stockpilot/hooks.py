app_name = "stockpilot"
app_title = "StockPilot"
app_publisher = "StockPilot"
app_description = "Inventory management enhancements for ERPNext."
app_email = ""
app_license = "MIT"

required_apps = ["erpnext"]

page_js = {
    "stockpilot-dashboard": "public/js/stock_dashboard.js",
    "stockpilot-inventory": "public/js/stock_inventory.js",
}

app_include_css = "/assets/stockpilot/css/stockpilot.css"

scheduler_events = {
    "daily": [
        "stockpilot.stock_management.notifications.send_low_stock_alerts",
    ],
}