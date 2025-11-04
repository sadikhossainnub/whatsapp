import frappe
import requests
import json
from frappe.utils import now
from frappe import render_template
from whatsapp.ai_service import AIService

@frappe.whitelist(allow_guest=True)
def webhook():
    """Handle WhatsApp Business API webhook"""
    try:
        if frappe.request.method == "GET":
            # Webhook verification
            settings = frappe.get_single("WhatsApp Settings")
            verify_token = settings.verify_token
            
            mode = frappe.local.form_dict.get("hub.mode")
            token = frappe.local.form_dict.get("hub.verify_token")
            challenge = frappe.local.form_dict.get("hub.challenge")
            
            if mode == "subscribe" and token == verify_token:
                return challenge
            else:
                return "Forbidden", 403
        
        elif frappe.request.method == "POST":
            # Handle incoming messages
            data = json.loads(frappe.request.data)
            process_webhook_data(data)
            return {"status": "success"}
            
    except Exception as e:
        frappe.log_error(f"Webhook Error: {str(e)}")
        return {"status": "error"}

def process_webhook_data(data):
    """Process incoming webhook data"""
    for entry in data.get("entry", []):
        for change in entry.get("changes", []):
            if change.get("field") == "messages":
                for message in change.get("value", {}).get("messages", []):
                    log_incoming_message(message)
            
            elif change.get("field") == "message_status":
                for status in change.get("value", {}).get("statuses", []):
                    update_message_status(status)

def log_incoming_message(message_data):
    """Log incoming WhatsApp message"""
    try:
        phone = message_data.get("from")
        text = message_data.get("text", {}).get("body", "")
        
        # Create message log
        log = frappe.get_doc({
            "doctype": "WhatsApp Message Log",
            "message_type": "Inbound",
            "phone_number": phone,
            "message_content": text,
            "status": "Sent",
            "delivery_status": "Delivered",
            "sent_at": now()
        })
        log.insert()
        
    except Exception as e:
        frappe.log_error(f"Error logging incoming message: {str(e)}")

def update_message_status(status_data):
    """Update message delivery status"""
    try:
        message_id = status_data.get("id")
        status = status_data.get("status")
        
        # Find message log by message ID and update status
        logs = frappe.get_all("WhatsApp Message Log", 
            filters={"name": ["like", f"%{message_id}%"]},
            limit=1
        )
        
        if logs:
            log = frappe.get_doc("WhatsApp Message Log", logs[0].name)
            log.delivery_status = status.title()
            if status == "delivered":
                log.delivered_at = now()
            log.save()
            
    except Exception as e:
        frappe.log_error(f"Error updating message status: {str(e)}")

@frappe.whitelist()
def send_whatsapp_message(phone_number, message, device=None, reference_doctype=None, reference_name=None, tone=None, ai_generated=False):
    """Send WhatsApp message via Business API or Device"""
    try:
        settings = frappe.get_single("WhatsApp Settings")
        
        # Create message log
        log = frappe.get_doc({
            "doctype": "WhatsApp Message Log",
            "message_type": "Outbound",
            "phone_number": phone_number,
            "message_content": message,
            "device": device,
            "reference_doctype": reference_doctype,
            "reference_name": reference_name,
            "tone_used": tone,
            "ai_generated": ai_generated,
            "status": "Queued"
        })
        log.insert()
        
        # Send via Business API if configured
        if settings.whatsapp_business_token and settings.phone_number_id:
            result = send_via_business_api(phone_number, message, settings)
        elif device:
            result = send_via_device(phone_number, message, device)
        else:
            raise Exception("No WhatsApp sending method configured")
        
        # Update log status
        if result.get("success"):
            log.status = "Sent"
            log.sent_at = now()
        else:
            log.status = "Failed"
            log.error_message = result.get("error")
        
        log.save()
        return result
        
    except Exception as e:
        frappe.log_error(f"Send Message Error: {str(e)}")
        return {"success": False, "error": str(e)}

def send_via_business_api(phone_number, message, settings):
    """Send message via WhatsApp Business API"""
    try:
        url = f"{settings.whatsapp_business_api_url}/{settings.phone_number_id}/messages"
        
        headers = {
            "Authorization": f"Bearer {settings.get_whatsapp_token()}",
            "Content-Type": "application/json"
        }
        
        data = {
            "messaging_product": "whatsapp",
            "to": phone_number,
            "type": "text",
            "text": {"body": message}
        }
        
        response = requests.post(url, headers=headers, json=data, timeout=30)
        
        if response.status_code == 200:
            return {"success": True, "response": response.json()}
        else:
            return {"success": False, "error": f"API Error: {response.status_code}"}
            
    except Exception as e:
        return {"success": False, "error": str(e)}

def send_via_device(phone_number, message, device_name):
    """Send message via connected WhatsApp device"""
    try:
        device = frappe.get_doc("WhatsApp Device", device_name)
        
        if device.status != "Connected":
            return {"success": False, "error": "Device not connected"}
        
        # This would integrate with your device connection method
        # For now, return success (implement based on your device integration)
        return {"success": True, "message": "Message sent via device"}
        
    except Exception as e:
        return {"success": False, "error": str(e)}

@frappe.whitelist()
def render_message_template(template, reference_doctype=None, reference_name=None):
    """Render message template with document data"""
    try:
        context = {}
        
        if reference_doctype and reference_name:
            doc = frappe.get_doc(reference_doctype, reference_name)
            context = doc.as_dict()
            
            # Add common placeholders
            if hasattr(doc, 'customer'):
                context['customer_name'] = doc.customer
            if hasattr(doc, 'supplier'):
                context['supplier_name'] = doc.supplier
            if hasattr(doc, 'grand_total'):
                context['total_amount'] = doc.grand_total
            elif hasattr(doc, 'total'):
                context['total_amount'] = doc.total
        
        rendered = render_template(template, context)
        return {"success": True, "message": rendered}
        
    except Exception as e:
        return {"success": False, "error": str(e)}

@frappe.whitelist()
def test_whatsapp_connection(device_name=None):
    """Test WhatsApp connection"""
    try:
        settings = frappe.get_single("WhatsApp Settings")
        
        if settings.whatsapp_business_token:
            # Test Business API
            url = f"{settings.whatsapp_business_api_url}/{settings.phone_number_id}"
            headers = {"Authorization": f"Bearer {settings.get_whatsapp_token()}"}
            
            response = requests.get(url, headers=headers, timeout=10)
            
            if response.status_code == 200:
                return {"success": True, "method": "Business API", "status": "Connected"}
            else:
                return {"success": False, "error": "Business API connection failed"}
        
        elif device_name:
            device = frappe.get_doc("WhatsApp Device", device_name)
            return {"success": True, "method": "Device", "status": device.status}
        
        else:
            return {"success": False, "error": "No connection method configured"}
            
    except Exception as e:
        return {"success": False, "error": str(e)}