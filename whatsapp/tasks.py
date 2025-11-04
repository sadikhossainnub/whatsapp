import frappe
from frappe.utils import add_days, now_datetime, getdate

def send_payment_reminders():
	"""Send automated payment reminders for overdue invoices"""
	try:
		settings = frappe.get_single("WhatsApp Settings")
		
		if not settings.enable_auto_notifications:
			return
		
		# Get overdue invoices
		overdue_invoices = frappe.get_all("Sales Invoice",
			filters={
				"status": ["!=", "Paid"],
				"due_date": ["<", getdate()],
				"outstanding_amount": [">", 0],
				"docstatus": 1
			},
			fields=["name", "customer", "outstanding_amount", "due_date"]
		)
		
		for invoice in overdue_invoices:
			# Check if reminder was sent in last 7 days
			recent_reminders = frappe.get_all("WhatsApp Message Log",
				filters={
					"reference_doctype": "Sales Invoice",
					"reference_name": invoice.name,
					"message_content": ["like", "%payment%"],
					"creation": [">", add_days(None, -7)]
				}
			)
			
			if not recent_reminders:
				doc = frappe.get_doc("Sales Invoice", invoice.name)
				from whatsapp.notifications import send_payment_reminder
				send_payment_reminder(doc, None)
		
		frappe.db.commit()
		
	except Exception as e:
		frappe.log_error(f"Payment reminder task error: {str(e)}")

def cleanup_old_logs():
	"""Clean up old WhatsApp message logs"""
	try:
		# Delete logs older than 90 days
		cutoff_date = add_days(None, -90)
		
		old_logs = frappe.get_all("WhatsApp Message Log",
			filters={"creation": ["<", cutoff_date]},
			pluck="name"
		)
		
		for log_name in old_logs:
			frappe.delete_doc("WhatsApp Message Log", log_name)
		
		frappe.db.commit()
		
	except Exception as e:
		frappe.log_error(f"Cleanup task error: {str(e)}")

def check_device_status():
	"""Check and update WhatsApp device connection status"""
	try:
		devices = frappe.get_all("WhatsApp Device",
			filters={"status": "Connected"},
			fields=["name", "last_seen"]
		)
		
		for device in devices:
			# If device hasn't been seen in 30 minutes, mark as disconnected
			if device.last_seen:
				time_diff = now_datetime() - device.last_seen
				if time_diff.total_seconds() > 1800:  # 30 minutes
					device_doc = frappe.get_doc("WhatsApp Device", device.name)
					device_doc.status = "Disconnected"
					device_doc.save()
		
		frappe.db.commit()
		
	except Exception as e:
		frappe.log_error(f"Device status check error: {str(e)}")