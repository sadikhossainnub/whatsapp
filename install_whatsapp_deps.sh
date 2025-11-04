#!/bin/bash

echo "Installing WhatsApp Web dependencies..."

# Install Node.js dependencies globally
npm install -g whatsapp-web.js qrcode

# Or install locally in the app directory
cd /home/primetechbd/frappe-bench/apps/whatsapp
npm init -y
npm install whatsapp-web.js qrcode

echo "WhatsApp Web dependencies installed successfully!"