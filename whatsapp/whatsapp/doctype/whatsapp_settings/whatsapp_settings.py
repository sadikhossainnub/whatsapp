import frappe
from frappe.model.document import Document

class WhatsAppSettings(Document):
	def validate(self):
		if self.webhook_url:
			return
		
		site_url = frappe.utils.get_url()
		self.webhook_url = f"{site_url}/api/method/whatsapp.api.webhook"
	
	def get_ai_api_key(self):
		if self.ai_provider == "OpenAI":
			return self.get_password("openai_api_key")
		elif self.ai_provider == "Google Gemini":
			return self.get_password("gemini_api_key")
		return None
	
	def get_whatsapp_token(self):
		return self.get_password("whatsapp_business_token")