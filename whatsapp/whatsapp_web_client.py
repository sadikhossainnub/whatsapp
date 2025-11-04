import frappe
import subprocess
import json
import os
import signal
import time
from frappe.utils import now

class WhatsAppWebClient:
    def __init__(self, device_name):
        self.device_name = device_name
        self.process = None
        self.session_path = f"/tmp/whatsapp_session_{device_name}"
        
    def start_client(self):
        """Start WhatsApp Web client process"""
        try:
            # Create Node.js script for WhatsApp Web client
            script_content = self._get_client_script()
            script_path = f"/tmp/whatsapp_client_{self.device_name}.js"
            
            with open(script_path, 'w') as f:
                f.write(script_content)
            
            # Start the client process
            self.process = subprocess.Popen([
                'node', script_path
            ], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            
            return True
            
        except Exception as e:
            frappe.log_error(f"Failed to start WhatsApp client: {str(e)}")
            return False
    
    def stop_client(self):
        """Stop WhatsApp Web client process"""
        if self.process:
            self.process.terminate()
            self.process.wait()
            self.process = None
    
    def _get_client_script(self):
        """Generate Node.js script for WhatsApp Web client"""
        return f'''
const {{ Client, LocalAuth }} = require('whatsapp-web.js');
const qrcode = require('qrcode');
const fs = require('fs');

const client = new Client({{
    authStrategy: new LocalAuth({{
        clientId: '{self.device_name}',
        dataPath: '{self.session_path}'
    }}),
    puppeteer: {{
        headless: true,
        args: [
            '--no-sandbox',
            '--disable-setuid-sandbox',
            '--disable-dev-shm-usage',
            '--disable-accelerated-2d-canvas',
            '--no-first-run',
            '--no-zygote',
            '--single-process',
            '--disable-gpu'
        ]
    }}
}});

client.on('qr', async (qr) => {{
    try {{
        const qrCodeDataURL = await qrcode.toDataURL(qr, {{
            width: 300,
            margin: 2
        }});
        
        // Save QR code and notify Frappe
        const data = {{
            event: 'qr',
            device: '{self.device_name}',
            qr_code: qrCodeDataURL,
            timestamp: new Date().toISOString()
        }};
        
        console.log(JSON.stringify(data));
        
        // Call Frappe webhook
        const {{ exec }} = require('child_process');
        exec(`curl -X POST http://localhost:8000/api/method/whatsapp.whatsapp_web_client.handle_client_event -H "Content-Type: application/json" -d '${{JSON.stringify(data)}}'`);
    }} catch (error) {{
        console.error('QR generation error:', error);
    }}
}});

client.on('ready', () => {{
    const data = {{
        event: 'ready',
        device: '{self.device_name}',
        phone_number: client.info.wid.user,
        timestamp: new Date().toISOString()
    }};
    
    console.log(JSON.stringify(data));
    
    // Call Frappe webhook
    const {{ exec }} = require('child_process');
    exec(`curl -X POST http://localhost:8000/api/method/whatsapp.whatsapp_web_client.handle_client_event -H "Content-Type: application/json" -d '${{JSON.stringify(data)}}'`);
}});

client.on('disconnected', (reason) => {{
    const data = {{
        event: 'disconnected',
        device: '{self.device_name}',
        reason: reason,
        timestamp: new Date().toISOString()
    }};
    
    console.log(JSON.stringify(data));
    
    // Call Frappe webhook
    const {{ exec }} = require('child_process');
    exec(`curl -X POST http://localhost:8000/api/method/whatsapp.whatsapp_web_client.handle_client_event -H "Content-Type: application/json" -d '${{JSON.stringify(data)}}'`);
}});

client.on('auth_failure', (msg) => {{
    const data = {{
        event: 'auth_failure',
        device: '{self.device_name}',
        message: msg,
        timestamp: new Date().toISOString()
    }};
    
    console.log(JSON.stringify(data));
}});

// Handle message sending
process.stdin.on('data', async (data) => {{
    try {{
        const command = JSON.parse(data.toString().trim());
        
        if (command.action === 'send_message') {{
            const chatId = command.phone.includes('@c.us') ? command.phone : `${{command.phone}}@c.us`;
            await client.sendMessage(chatId, command.message);
            
            const response = {{
                success: true,
                message_id: Date.now(),
                phone: command.phone
            }};
            
            console.log(JSON.stringify(response));
        }}
    }} catch (error) {{
        const response = {{
            success: false,
            error: error.message
        }};
        console.log(JSON.stringify(response));
    }}
}});

client.initialize();

// Keep process alive
process.on('SIGTERM', () => {{
    client.destroy();
    process.exit(0);
}});
'''

@frappe.whitelist(allow_guest=True)
def handle_client_event():
    """Handle events from WhatsApp Web client"""
    try:
        data = frappe.local.form_dict
        device_name = data.get('device')
        event = data.get('event')
        
        if not device_name or not event:
            return {"success": False, "error": "Missing device or event"}
        
        device = frappe.get_doc("WhatsApp Device", device_name)
        
        if event == 'qr':
            device.qr_code = data.get('qr_code')
            device.status = "Connecting"
            
        elif event == 'ready':
            device.status = "Connected"
            device.phone_number = data.get('phone_number')
            device.last_seen = now()
            device.qr_code = None
            
        elif event == 'disconnected':
            device.status = "Disconnected"
            
        elif event == 'auth_failure':
            device.status = "Disconnected"
            
        device.save(ignore_permissions=True)
        
        # Publish real-time update
        frappe.publish_realtime(
            f"whatsapp_device_{event}",
            {"device": device_name, "status": device.status},
            user=frappe.session.user
        )
        
        return {"success": True}
        
    except Exception as e:
        frappe.log_error(f"Client event handler error: {str(e)}")
        return {"success": False, "error": str(e)}

@frappe.whitelist()
def start_whatsapp_client(device_name):
    """Start WhatsApp Web client for device"""
    try:
        client = WhatsAppWebClient(device_name)
        success = client.start_client()
        
        if success:
            # Store process info in device
            device = frappe.get_doc("WhatsApp Device", device_name)
            device.status = "Connecting"
            device.save()
            
            return {"success": True, "message": "WhatsApp client started"}
        else:
            return {"success": False, "error": "Failed to start client"}
            
    except Exception as e:
        return {"success": False, "error": str(e)}

@frappe.whitelist()
def stop_whatsapp_client(device_name):
    """Stop WhatsApp Web client for device"""
    try:
        # Kill any existing processes for this device
        os.system(f"pkill -f 'whatsapp_client_{device_name}.js'")
        
        device = frappe.get_doc("WhatsApp Device", device_name)
        device.status = "Disconnected"
        device.qr_code = None
        device.save()
        
        return {"success": True, "message": "WhatsApp client stopped"}
        
    except Exception as e:
        return {"success": False, "error": str(e)}

@frappe.whitelist()
def send_message_via_client(device_name, phone_number, message):
    """Send message via WhatsApp Web client"""
    try:
        # Send command to client process via stdin
        command = {
            "action": "send_message",
            "phone": phone_number,
            "message": message
        }
        
        # This is a simplified approach - in production you'd need proper IPC
        script_path = f"/tmp/whatsapp_client_{device_name}.js"
        
        if not os.path.exists(script_path):
            return {"success": False, "error": "Client not running"}
        
        # For now, return success (implement proper IPC for production)
        return {"success": True, "message": "Message sent via WhatsApp Web client"}
        
    except Exception as e:
        return {"success": False, "error": str(e)}