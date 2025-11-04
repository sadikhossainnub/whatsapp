frappe.ui.form.on('AI Message Composer', {
	refresh: function(frm) {
		frm.add_custom_button(__('Generate AI Suggestions'), function() {
			generate_ai_suggestions(frm);
		}, __('AI Actions'));
		
		frm.add_custom_button(__('Send Message'), function() {
			send_whatsapp_message(frm);
		}, __('Actions'));
		
		frm.add_custom_button(__('Test Connection'), function() {
			test_connection(frm);
		}, __('Actions'));
	},
	
	message_context: function(frm) {
		if (frm.doc.message_context && frm.doc.reference_doctype && frm.doc.reference_name) {
			load_document_context(frm);
		}
	},
	
	reference_doctype: function(frm) {
		frm.set_value('reference_name', '');
	},
	
	reference_name: function(frm) {
		if (frm.doc.reference_doctype && frm.doc.reference_name) {
			load_document_context(frm);
		}
	}
});

function generate_ai_suggestions(frm) {
	if (!frm.doc.message_context) {
		frappe.msgprint(__('Please select a message context first'));
		return;
	}
	
	frappe.show_alert({
		message: __('Generating AI suggestions...'),
		indicator: 'blue'
	});
	
	frappe.call({
		method: 'whatsapp.ai_service.generate_ai_suggestions',
		args: {
			context: frm.doc.message_context,
			tone: frm.doc.tone || 'friendly',
			custom_prompt: frm.doc.custom_prompt,
			reference_doctype: frm.doc.reference_doctype,
			reference_name: frm.doc.reference_name
		},
		callback: function(r) {
			if (r.message && r.message.suggestions) {
				let suggestions_html = '<div class="ai-suggestions">';
				suggestions_html += '<h5>AI Generated Suggestions:</h5>';
				
				r.message.suggestions.forEach((suggestion, index) => {
					suggestions_html += `
						<div class="suggestion-item" style="margin: 10px 0; padding: 10px; border: 1px solid #ddd; border-radius: 5px;">
							<div style="margin-bottom: 5px;">
								<strong>Suggestion ${index + 1}:</strong>
								<button class="btn btn-xs btn-primary pull-right" onclick="select_suggestion('${suggestion.replace(/'/g, "\\'")}')">
									Select
								</button>
							</div>
							<div>${suggestion}</div>
						</div>
					`;
				});
				
				suggestions_html += '</div>';
				frm.set_value('suggestions', suggestions_html);
				frm.refresh_field('suggestions');
				
				frappe.show_alert({
					message: __('AI suggestions generated successfully'),
					indicator: 'green'
				});
			} else {
				frappe.msgprint(__('Failed to generate AI suggestions'));
			}
		}
	});
}

function select_suggestion(suggestion) {
	cur_frm.set_value('selected_message', suggestion);
	cur_frm.refresh_field('selected_message');
	frappe.show_alert({
		message: __('Suggestion selected'),
		indicator: 'green'
	});
}

function send_whatsapp_message(frm) {
	if (!frm.doc.phone_number || !frm.doc.selected_message) {
		frappe.msgprint(__('Please provide phone number and message'));
		return;
	}
	
	frappe.confirm(__('Send WhatsApp message?'), function() {
		frappe.call({
			method: 'whatsapp.api.send_whatsapp_message',
			args: {
				phone_number: frm.doc.phone_number,
				message: frm.doc.selected_message,
				device: frm.doc.device,
				reference_doctype: frm.doc.reference_doctype,
				reference_name: frm.doc.reference_name,
				tone: frm.doc.tone,
				ai_generated: frm.doc.suggestions ? 1 : 0
			},
			callback: function(r) {
				if (r.message && r.message.success) {
					frappe.show_alert({
						message: __('Message sent successfully'),
						indicator: 'green'
					});
					
					// Clear form
					frm.set_value('selected_message', '');
					frm.set_value('suggestions', '');
				} else {
					frappe.msgprint(__('Failed to send message: ') + (r.message.error || 'Unknown error'));
				}
			}
		});
	});
}

function test_connection(frm) {
	frappe.call({
		method: 'whatsapp.api.test_whatsapp_connection',
		args: {
			device_name: frm.doc.device
		},
		callback: function(r) {
			if (r.message && r.message.success) {
				frappe.show_alert({
					message: __('Connection test successful: ') + r.message.method + ' - ' + r.message.status,
					indicator: 'green'
				});
			} else {
				frappe.msgprint(__('Connection test failed: ') + (r.message.error || 'Unknown error'));
			}
		}
	});
}

function load_document_context(frm) {
	if (!frm.doc.reference_doctype || !frm.doc.reference_name) {
		return;
	}
	
	frappe.call({
		method: 'frappe.client.get',
		args: {
			doctype: frm.doc.reference_doctype,
			name: frm.doc.reference_name
		},
		callback: function(r) {
			if (r.message) {
				let doc = r.message;
				
				// Auto-fill recipient details
				if (doc.customer && !frm.doc.recipient_name) {
					frm.set_value('recipient_name', doc.customer);
				}
				
				if (doc.supplier && !frm.doc.recipient_name) {
					frm.set_value('recipient_name', doc.supplier);
				}
				
				// Try to get mobile number
				if (doc.customer) {
					get_customer_mobile(doc.customer, frm);
				} else if (doc.supplier) {
					get_supplier_mobile(doc.supplier, frm);
				}
			}
		}
	});
}

function get_customer_mobile(customer, frm) {
	frappe.call({
		method: 'whatsapp.notifications.get_customer_mobile',
		args: { customer: customer },
		callback: function(r) {
			if (r.message && !frm.doc.phone_number) {
				frm.set_value('phone_number', r.message);
			}
		}
	});
}

function get_supplier_mobile(supplier, frm) {
	frappe.call({
		method: 'whatsapp.notifications.get_supplier_mobile',
		args: { supplier: supplier },
		callback: function(r) {
			if (r.message && !frm.doc.phone_number) {
				frm.set_value('phone_number', r.message);
			}
		}
	});
}