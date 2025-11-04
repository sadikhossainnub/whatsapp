import frappe
import requests
import json

class AIService:
	def __init__(self):
		self.settings = frappe.get_single("WhatsApp Settings")
	
	def generate_message_suggestions(self, context, tone="friendly", custom_prompt=None, reference_doc=None):
		"""Generate AI message suggestions based on context"""
		try:
			if self.settings.ai_provider == "OpenAI":
				return self._generate_openai_suggestions(context, tone, custom_prompt, reference_doc)
			elif self.settings.ai_provider == "Google Gemini":
				return self._generate_gemini_suggestions(context, tone, custom_prompt, reference_doc)
			else:
				return ["AI provider not configured"]
		except Exception as e:
			frappe.log_error(f"AI Service Error: {str(e)}")
			return [f"Error generating suggestions: {str(e)}"]
	
	def _generate_openai_suggestions(self, context, tone, custom_prompt, reference_doc):
		"""Generate suggestions using OpenAI GPT"""
		api_key = self.settings.get_ai_api_key()
		if not api_key:
			return ["OpenAI API key not configured"]
		
		# Build context from reference document
		doc_context = ""
		if reference_doc:
			doc_context = self._build_document_context(reference_doc)
		
		# Build prompt
		system_prompt = f"""You are a professional WhatsApp message composer. Generate 3 different message suggestions with a {tone} tone for {context}.
		
		Document Context: {doc_context}
		
		Guidelines:
		- Keep messages concise and appropriate for WhatsApp
		- Use placeholders like {{{{ customer_name }}}}, {{{{ total_amount }}}} for dynamic content
		- Maintain {tone} tone throughout
		- Include relevant emojis where appropriate
		- Each suggestion should be different in approach but maintain professionalism
		"""
		
		if custom_prompt:
			system_prompt += f"\n\nAdditional Instructions: {custom_prompt}"
		
		headers = {
			"Authorization": f"Bearer {api_key}",
			"Content-Type": "application/json"
		}
		
		data = {
			"model": "gpt-3.5-turbo",
			"messages": [
				{"role": "system", "content": system_prompt},
				{"role": "user", "content": f"Generate WhatsApp message suggestions for: {context}"}
			],
			"max_tokens": 500,
			"temperature": 0.7
		}
		
		response = requests.post(
			"https://api.openai.com/v1/chat/completions",
			headers=headers,
			json=data,
			timeout=30
		)
		
		if response.status_code == 200:
			result = response.json()
			content = result["choices"][0]["message"]["content"]
			return content.split("\n\n") if "\n\n" in content else [content]
		else:
			return [f"OpenAI API Error: {response.status_code}"]
	
	def _generate_gemini_suggestions(self, context, tone, custom_prompt, reference_doc):
		"""Generate suggestions using Google Gemini"""
		api_key = self.settings.get_ai_api_key()
		if not api_key:
			return ["Google Gemini API key not configured"]
		
		# Build context from reference document
		doc_context = ""
		if reference_doc:
			doc_context = self._build_document_context(reference_doc)
		
		prompt = f"""Generate 3 different WhatsApp message suggestions with a {tone} tone for {context}.
		
		Document Context: {doc_context}
		
		Guidelines:
		- Keep messages concise and appropriate for WhatsApp
		- Use placeholders like {{{{ customer_name }}}}, {{{{ total_amount }}}} for dynamic content
		- Maintain {tone} tone throughout
		- Include relevant emojis where appropriate
		- Each suggestion should be different in approach but maintain professionalism
		"""
		
		if custom_prompt:
			prompt += f"\n\nAdditional Instructions: {custom_prompt}"
		
		headers = {
			"Content-Type": "application/json"
		}
		
		data = {
			"contents": [{
				"parts": [{"text": prompt}]
			}]
		}
		
		response = requests.post(
			f"https://generativelanguage.googleapis.com/v1beta/models/gemini-pro:generateContent?key={api_key}",
			headers=headers,
			json=data,
			timeout=30
		)
		
		if response.status_code == 200:
			result = response.json()
			content = result["candidates"][0]["content"]["parts"][0]["text"]
			return content.split("\n\n") if "\n\n" in content else [content]
		else:
			return [f"Gemini API Error: {response.status_code}"]
	
	def _build_document_context(self, reference_doc):
		"""Build context string from reference document"""
		if not reference_doc:
			return ""
		
		try:
			doc = frappe.get_doc(reference_doc.get("doctype"), reference_doc.get("name"))
			context_fields = []
			
			# Common fields to extract context from
			field_mapping = {
				"customer": "customer_name",
				"supplier": "supplier_name", 
				"total": "total_amount",
				"grand_total": "total_amount",
				"outstanding_amount": "outstanding_amount",
				"due_date": "due_date",
				"name": "document_name"
			}
			
			for field, placeholder in field_mapping.items():
				if hasattr(doc, field) and getattr(doc, field):
					context_fields.append(f"{placeholder}: {getattr(doc, field)}")
			
			return ", ".join(context_fields)
		except Exception as e:
			frappe.log_error(f"Error building document context: {str(e)}")
			return ""

@frappe.whitelist()
def generate_ai_suggestions(context, tone="friendly", custom_prompt=None, reference_doctype=None, reference_name=None):
	"""API endpoint to generate AI suggestions"""
	reference_doc = None
	if reference_doctype and reference_name:
		reference_doc = {"doctype": reference_doctype, "name": reference_name}
	
	ai_service = AIService()
	suggestions = ai_service.generate_message_suggestions(context, tone, custom_prompt, reference_doc)
	
	return {
		"suggestions": suggestions,
		"context": context,
		"tone": tone
	}