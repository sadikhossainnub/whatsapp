# WhatsApp Integration for Frappe

A comprehensive WhatsApp integration app for Frappe/ERPNext with AI-powered messaging, automated notifications, and dual connectivity options.

## ✨ Features

- **AI-Powered Messaging**: OpenAI GPT & Google Gemini integration for smart message generation
- **WhatsApp Web Integration**: Real QR-based device linking using whatsapp-web.js
- **WhatsApp Business API**: Enterprise messaging support
- **Automated Notifications**: Document-triggered messages (Sales Orders, Invoices, etc.)
- **Message Logging**: Complete audit trail with delivery tracking
- **Role-Based Access**: Granular permissions for messaging features

## 🚀 Installation

### Prerequisites
- Node.js (v14 or higher)
- Python 3.8+
- Frappe/ERPNext

### Quick Install
```bash
# Get the app
cd $FRAPPE_BENCH_PATH
bench get-app https://github.com/your-repo/whatsapp

# Install dependencies
cd apps/whatsapp
./install_whatsapp_deps.sh

# Install app
bench install-app whatsapp
bench migrate
bench build
```

### Manual Install
```bash
# Install Node.js dependencies
npm install -g whatsapp-web.js qrcode

# Install Python dependencies  
pip install qrcode[pil] requests openai google-generativeai

# Install app
bench install-app whatsapp
bench migrate
bench build
```

## ⚙️ Configuration

### 1. WhatsApp Settings
Navigate to **WhatsApp > WhatsApp Settings**:

**AI Configuration:**
- AI Provider: OpenAI / Google Gemini
- API Keys: Add your OpenAI or Gemini API key
- Default Tone: friendly / formal / urgent

**Business API (Optional):**
- API URL: `https://graph.facebook.com/v18.0`
- Access Token: Your WhatsApp Business token
- Phone Number ID: Your business phone number ID

### 2. Device Linking
1. Go to **WhatsApp > WhatsApp Device**
2. Create new device with unique name
3. Click **Generate QR Code**
4. Scan with WhatsApp mobile app
5. Device connects automatically

## 📱 Usage

### AI Message Composer
1. Open **WhatsApp > AI Message Composer**
2. Enter recipient phone number
3. Select context (Sales Order, Payment Reminder, etc.)
4. Choose tone and add custom prompt
5. Generate AI suggestions
6. Select and send message

### Automated Notifications
Configure templates in WhatsApp Settings:
```jinja
Sales Order: "Hello {{ customer_name }}, your order {{ name }} for {{ total_amount }} has been confirmed! 📦"
Payment Reminder: "Dear {{ customer_name }}, payment of {{ outstanding_amount }} is due for invoice {{ name }}. 💳"
```

### API Usage
```python
# Send message
frappe.call({
    'method': 'whatsapp.api.send_whatsapp_message',
    'args': {
        'phone_number': '+1234567890',
        'message': 'Hello World',
        'device': 'My Device'
    }
})

# Generate AI suggestions
frappe.call({
    'method': 'whatsapp.ai_service.generate_ai_suggestions',
    'args': {
        'context': 'Sales Order Confirmation',
        'tone': 'friendly'
    }
})
```

## 🔧 Troubleshooting

**QR Code Issues:**
- Ensure Node.js dependencies are installed
- Check device name is unique
- Verify WhatsApp Web client process is running

**AI Not Working:**
- Verify API keys in WhatsApp Settings
- Check internet connectivity
- Review error logs

**Messages Not Sending:**
- Confirm device connection status
- Verify phone number format (+country_code)
- Check WhatsApp Web session

## 🛡️ Security

- Encrypted credential storage
- Role-based access control
- Audit trail for all messages
- Webhook verification tokens

## 📄 License

MIT License

## 🆘 Support

For issues and feature requests, create a GitHub issue with:
1. Error logs and configuration
2. Steps to reproduce
3. Expected vs actual behavior

---

**Built for the Frappe Community** 🚀