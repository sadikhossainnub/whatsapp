import frappe

def after_install():
	"""Setup default configurations after app installation"""
	
	# Create default WhatsApp Settings
	if not frappe.db.exists("WhatsApp Settings", "WhatsApp Settings"):
		settings = frappe.get_doc({
			"doctype": "WhatsApp Settings",
			"enable_auto_notifications": 1,
			"ai_provider": "OpenAI",
			"default_tone": "friendly",
			"sales_order_template": "Hello {{ customer_name }}, your order {{ name }} for {{ total_amount }} has been confirmed. Thank you! 📦",
			"purchase_order_template": "Dear {{ supplier_name }}, purchase order {{ name }} for {{ total_amount }} has been approved. 📋",
			"payment_reminder_template": "Dear {{ customer_name }}, payment of {{ outstanding_amount }} is due for invoice {{ name }}. Please settle at your earliest convenience. 💳"
		})
		settings.insert()
	
	# Create custom fields for mobile numbers if they don't exist
	create_custom_fields()
	
	# Setup permissions
	setup_permissions()

def create_custom_fields():
	"""Create custom fields for mobile numbers in Customer and Supplier"""
	
	# Customer mobile field
	if not frappe.db.exists("Custom Field", {"dt": "Customer", "fieldname": "mobile_no"}):
		frappe.get_doc({
			"doctype": "Custom Field",
			"dt": "Customer",
			"fieldname": "mobile_no",
			"fieldtype": "Data",
			"label": "Mobile Number",
			"insert_after": "customer_name"
		}).insert()
	
	# Supplier mobile field  
	if not frappe.db.exists("Custom Field", {"dt": "Supplier", "fieldname": "mobile_no"}):
		frappe.get_doc({
			"doctype": "Custom Field",
			"dt": "Supplier", 
			"fieldname": "mobile_no",
			"fieldtype": "Data",
			"label": "Mobile Number",
			"insert_after": "supplier_name"
		}).insert()

def setup_permissions():
	"""Setup role-based permissions"""
	
	# WhatsApp User role permissions
	doctypes_permissions = [
		{
			"doctype": "AI Message Composer",
			"permissions": {"read": 1, "write": 1, "create": 1}
		},
		{
			"doctype": "WhatsApp Message Log", 
			"permissions": {"read": 1}
		},
		{
			"doctype": "WhatsApp Device",
			"permissions": {"read": 1}
		}
	]
	
	for perm in doctypes_permissions:
		if not frappe.db.exists("Custom DocPerm", {
			"parent": perm["doctype"],
			"role": "WhatsApp User"
		}):
			frappe.get_doc({
				"doctype": "Custom DocPerm",
				"parent": perm["doctype"],
				"parenttype": "DocType",
				"parentfield": "permissions",
				"role": "WhatsApp User",
				**perm["permissions"]
			}).insert()