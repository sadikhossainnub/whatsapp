import frappe
import json
import time
from frappe.utils import now

@frappe.whitelist(allow_guest=True)
def device_status_webhook():
    """Handle device status updates from WhatsApp client"""
    try:
        data = frappe.local.form_dict
        
        device_name = data.get('device_name')
        status = data.get('status')
        phone_number = data.get('phone_number')
        
        if device_name and status:
            device = frappe.get_doc("WhatsApp Device", device_name)
            device.status = status
            device.last_seen = now()
            
            if status == "Connected" and phone_number:
                device.phone_number = phone_number
            
            device.save(ignore_permissions=True)
            
            # Publish real-time update
            frappe.publish_realtime(
                "whatsapp_device_status",
                {"device": device_name, "status": status, "phone": phone_number},
                user=frappe.session.user
            )
        
        return {"success": True}
        
    except Exception as e:
        frappe.log_error(f"Device status webhook error: {str(e)}")
        return {"success": False, "error": str(e)}

@frappe.whitelist()
def simulate_device_connection(device_name, phone_number=None):
    """Simulate device connection for testing"""
    try:
        device = frappe.get_doc("WhatsApp Device", device_name)
        device.status = "Connected"
        device.last_seen = now()
        
        if phone_number:
            device.phone_number = phone_number
        else:
            device.phone_number = "+1234567890"  # Default for testing
        
        device.save()
        
        frappe.publish_realtime(
            "whatsapp_device_connected",
            {"device": device_name, "status": "Connected", "phone": device.phone_number}
        )
        
        return {"success": True, "message": "Device connected successfully"}
        
    except Exception as e:
        return {"success": False, "error": str(e)}