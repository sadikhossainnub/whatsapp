import frappe
from frappe.model.document import Document
from frappe.utils import now
import qrcode
import io
import base64
import json
import secrets
import time

class WhatsAppDevice(Document):
    def validate(self):
        if not self.device_name:
            frappe.throw("Device Name is required")
    
    def generate_qr(self):
        """Generate QR code for device linking via WhatsApp Web client"""
        try:
            from whatsapp.whatsapp_web_client import start_whatsapp_client
            
            # Start WhatsApp Web client
            result = start_whatsapp_client(self.name)
            
            if result.get('success'):
                self.status = "Connecting"
                self.save()
                return {"success": True, "message": "WhatsApp client started, QR will be generated"}
            else:
                frappe.throw(result.get('error', 'Failed to start WhatsApp client'))
            
        except Exception as e:
            frappe.log_error(f"QR Generation Error: {str(e)}")
            frappe.throw(f"Failed to generate QR code: {str(e)}")
    
    def link_device(self, session_data, phone_number=None):
        """Link device with session data"""
        try:
            self.session_data = json.dumps(session_data) if isinstance(session_data, dict) else session_data
            self.status = "Connected"
            self.last_seen = now()
            
            if phone_number:
                self.phone_number = phone_number
            
            self.save()
            
            frappe.publish_realtime(
                "device_connected",
                {"device_name": self.name, "status": "Connected"},
                user=frappe.session.user
            )
            
        except Exception as e:
            frappe.log_error(f"Device Link Error: {str(e)}")
            frappe.throw(f"Failed to link device: {str(e)}")
    
    def disconnect_device(self):
        """Disconnect device"""
        try:
            from whatsapp.whatsapp_web_client import stop_whatsapp_client
            stop_whatsapp_client(self.name)
            
            self.status = "Disconnected"
            self.session_data = None
            self.qr_code = None
            self.save()
            
            frappe.publish_realtime(
                "device_disconnected",
                {"device_name": self.name, "status": "Disconnected"},
                user=frappe.session.user
            )
        except Exception as e:
            frappe.log_error(f"Disconnect Error: {str(e)}")
            frappe.throw(f"Failed to disconnect device: {str(e)}")
    
    def update_last_seen(self):
        """Update last seen timestamp"""
        self.last_seen = now()
        self.save(ignore_permissions=True)
    
    def send_test_message(self, phone_number, message="Test message from Frappe WhatsApp Integration"):
        """Send test message to verify connection"""
        if self.status != "Connected":
            frappe.throw("Device not connected")
        
        try:
            from whatsapp.whatsapp_web_client import send_message_via_client
            result = send_message_via_client(self.name, phone_number, message)
            return result
            
        except Exception as e:
            frappe.log_error(f"Test Message Error: {str(e)}")
            return {"success": False, "error": str(e)}

@frappe.whitelist()
def get_qr_code(device_name):
    """API to get QR code for device"""
    try:
        device = frappe.get_doc("WhatsApp Device", device_name)
        result = device.generate_qr()
        return result
    except Exception as e:
        return {"success": False, "error": str(e)}

@frappe.whitelist()
def link_device_session(device_name, session_data, phone_number=None):
    """API to link device with session"""
    try:
        device = frappe.get_doc("WhatsApp Device", device_name)
        device.link_device(session_data, phone_number)
        return {
            "success": True,
            "message": "Device linked successfully",
            "device_name": device_name,
            "status": device.status
        }
    except Exception as e:
        return {"success": False, "error": str(e)}

@frappe.whitelist()
def disconnect_device(device_name):
    """API to disconnect device"""
    try:
        device = frappe.get_doc("WhatsApp Device", device_name)
        device.disconnect_device()
        return {
            "success": True,
            "message": "Device disconnected successfully",
            "device_name": device_name
        }
    except Exception as e:
        return {"success": False, "error": str(e)}

@frappe.whitelist()
def send_test_message(device_name, phone_number, message=None):
    """API to send test message"""
    try:
        device = frappe.get_doc("WhatsApp Device", device_name)
        result = device.send_test_message(phone_number, message)
        return result
    except Exception as e:
        return {"success": False, "error": str(e)}

@frappe.whitelist()
def get_device_list():
    """Get list of all WhatsApp devices with status"""
    devices = frappe.get_all("WhatsApp Device",
        fields=["name", "device_name", "status", "phone_number", "last_seen"],
        order_by="creation desc"
    )
    return devices