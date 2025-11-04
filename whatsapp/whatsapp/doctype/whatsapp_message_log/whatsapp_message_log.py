import frappe
from frappe.model.document import Document
from frappe.utils import now

class WhatsAppMessageLog(Document):
	def before_insert(self):
		if not self.sent_at and self.status == "Sent":
			self.sent_at = now()
	
	def on_update(self):
		if self.status == "Sent" and not self.sent_at:
			self.sent_at = now()
		
		if self.delivery_status == "Delivered" and not self.delivered_at:
			self.delivered_at = now()