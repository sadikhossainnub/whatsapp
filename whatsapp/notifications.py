import frappe
from frappe import render_template
from whatsapp.api import send_whatsapp_message

def send_sales_order_notification(doc, method):
	"""Send WhatsApp notification for Sales Order submission"""
	settings = frappe.get_single("WhatsApp Settings")
	
	if not settings.enable_auto_notifications or not settings.sales_order_template:
		return
	
	if not doc.customer or not hasattr(doc, 'contact_mobile'):
		return
	
	try:
		# Get customer mobile number
		mobile = get_customer_mobile(doc.customer)
		if not mobile:
			return
		
		# Render message template
		context = {
			'customer_name': doc.customer,
			'name': doc.name,
			'total': doc.grand_total,
			'delivery_date': doc.delivery_date
		}
		
		message = render_template(settings.sales_order_template, context)
		
		# Send WhatsApp message
		send_whatsapp_message(
			phone_number=mobile,
			message=message,
			reference_doctype="Sales Order",
			reference_name=doc.name,
			tone="friendly"
		)
		
	except Exception as e:
		frappe.log_error(f"Sales Order WhatsApp notification error: {str(e)}")

def send_purchase_order_notification(doc, method):
	"""Send WhatsApp notification for Purchase Order approval"""
	settings = frappe.get_single("WhatsApp Settings")
	
	if not settings.enable_auto_notifications or not settings.purchase_order_template:
		return
	
	try:
		# Get supplier mobile number
		mobile = get_supplier_mobile(doc.supplier)
		if not mobile:
			return
		
		# Render message template
		context = {
			'supplier_name': doc.supplier,
			'name': doc.name,
			'total': doc.grand_total,
			'schedule_date': doc.schedule_date
		}
		
		message = render_template(settings.purchase_order_template, context)
		
		# Send WhatsApp message
		send_whatsapp_message(
			phone_number=mobile,
			message=message,
			reference_doctype="Purchase Order",
			reference_name=doc.name,
			tone="formal"
		)
		
	except Exception as e:
		frappe.log_error(f"Purchase Order WhatsApp notification error: {str(e)}")

def send_payment_reminder(doc, method):
	"""Send WhatsApp payment reminder"""
	settings = frappe.get_single("WhatsApp Settings")
	
	if not settings.enable_auto_notifications or not settings.payment_reminder_template:
		return
	
	if doc.outstanding_amount <= 0:
		return
	
	try:
		# Get customer mobile number
		mobile = get_customer_mobile(doc.customer)
		if not mobile:
			return
		
		# Render message template
		context = {
			'customer_name': doc.customer,
			'name': doc.name,
			'outstanding_amount': doc.outstanding_amount,
			'due_date': doc.due_date
		}
		
		message = render_template(settings.payment_reminder_template, context)
		
		# Send WhatsApp message
		send_whatsapp_message(
			phone_number=mobile,
			message=message,
			reference_doctype="Sales Invoice",
			reference_name=doc.name,
			tone="urgent"
		)
		
	except Exception as e:
		frappe.log_error(f"Payment reminder WhatsApp notification error: {str(e)}")

def get_customer_mobile(customer):
	"""Get customer mobile number"""
	try:
		# Try to get from Customer doctype
		customer_doc = frappe.get_doc("Customer", customer)
		if customer_doc.mobile_no:
			return customer_doc.mobile_no
		
		# Try to get from Contact
		contacts = frappe.get_all("Contact", 
			filters={"link_doctype": "Customer", "link_name": customer},
			fields=["mobile_no"]
		)
		
		for contact in contacts:
			if contact.mobile_no:
				return contact.mobile_no
		
		return None
		
	except Exception as e:
		frappe.log_error(f"Error getting customer mobile: {str(e)}")
		return None

def get_supplier_mobile(supplier):
	"""Get supplier mobile number"""
	try:
		# Try to get from Supplier doctype
		supplier_doc = frappe.get_doc("Supplier", supplier)
		if hasattr(supplier_doc, 'mobile_no') and supplier_doc.mobile_no:
			return supplier_doc.mobile_no
		
		# Try to get from Contact
		contacts = frappe.get_all("Contact",
			filters={"link_doctype": "Supplier", "link_name": supplier},
			fields=["mobile_no"]
		)
		
		for contact in contacts:
			if contact.mobile_no:
				return contact.mobile_no
		
		return None
		
	except Exception as e:
		frappe.log_error(f"Error getting supplier mobile: {str(e)}")
		return None

@frappe.whitelist()
def send_custom_notification(doctype, docname, message_template, phone_number=None):
	"""Send custom WhatsApp notification"""
	try:
		doc = frappe.get_doc(doctype, docname)
		
		if not phone_number:
			if doctype == "Sales Order" or doctype == "Sales Invoice":
				phone_number = get_customer_mobile(doc.customer)
			elif doctype == "Purchase Order":
				phone_number = get_supplier_mobile(doc.supplier)
		
		if not phone_number:
			return {"success": False, "error": "Phone number not found"}
		
		# Render message template
		context = doc.as_dict()
		message = render_template(message_template, context)
		
		# Send WhatsApp message
		result = send_whatsapp_message(
			phone_number=phone_number,
			message=message,
			reference_doctype=doctype,
			reference_name=docname
		)
		
		return result
		
	except Exception as e:
		frappe.log_error(f"Custom notification error: {str(e)}")
		return {"success": False, "error": str(e)}