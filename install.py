#!/usr/bin/env python3

import subprocess
import sys
import os

def install_whatsapp_app():
    """Install WhatsApp integration app with all dependencies"""
    
    print("🚀 Installing WhatsApp Integration App for Frappe...")
    
    try:
        # Install Python dependencies
        print("📦 Installing Python dependencies...")
        subprocess.run([
            sys.executable, "-m", "pip", "install", 
            "qrcode[pil]", "requests>=2.25.1", "openai>=1.0.0", "google-generativeai>=0.3.0"
        ], check=True)
        
        # Install the app
        print("🔧 Installing WhatsApp app...")
        subprocess.run(["bench", "install-app", "whatsapp"], check=True)
        
        # Run migrations
        print("🔄 Running migrations...")
        subprocess.run(["bench", "migrate"], check=True)
        
        # Build assets
        print("🎨 Building assets...")
        subprocess.run(["bench", "build"], check=True)
        
        print("✅ WhatsApp Integration App installed successfully!")
        print("\n📋 Next Steps:")
        print("1. Go to WhatsApp Settings to configure API credentials")
        print("2. Create a WhatsApp Device for QR-based linking")
        print("3. Use AI Message Composer for intelligent messaging")
        print("4. Configure notification templates for automated messages")
        
    except subprocess.CalledProcessError as e:
        print(f"❌ Installation failed: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    install_whatsapp_app()