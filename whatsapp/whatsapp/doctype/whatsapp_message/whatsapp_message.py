import frappe
from frappe.model.document import Document
from datetime import datetime

class WhatsAppMessage(Document):
    def before_insert(self):
        self.sent_at = datetime.now()

@frappe.whitelist()
def send_message(device_name, phone, message):
    """API to send WhatsApp message"""
    device = frappe.get_doc("WhatsApp Device", device_name)
    return device.send_message(phone, message)