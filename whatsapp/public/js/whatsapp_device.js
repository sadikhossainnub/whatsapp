frappe.ui.form.on('WhatsApp Device', {
	refresh: function(frm) {
		// Add custom buttons based on device status
		if (frm.doc.status === 'Disconnected' || !frm.doc.status) {
			frm.add_custom_button(__('Generate QR Code'), function() {
				generate_qr_code(frm);
			}, __('Device Actions'));
		}
		
		if (frm.doc.status === 'Connecting') {
			frm.add_custom_button(__('Simulate Connection'), function() {
				simulate_connection(frm);
			}, __('Device Actions'));
		}
		
		if (frm.doc.status === 'Connected') {
			frm.add_custom_button(__('Send Test Message'), function() {
				send_test_message(frm);
			}, __('Device Actions'));
			
			frm.add_custom_button(__('Disconnect Device'), function() {
				disconnect_device(frm);
			}, __('Device Actions'));
		}
		
		// Add refresh status button
		frm.add_custom_button(__('Refresh Status'), function() {
			frm.reload_doc();
		}, __('Device Actions'));
		
		// Display QR code if available
		if (frm.doc.qr_code && frm.doc.status === 'Connecting') {
			display_qr_code(frm);
		}
		
		// Set status indicator
		set_status_indicator(frm);
	},
	
	status: function(frm) {
		set_status_indicator(frm);
	}
});

function generate_qr_code(frm) {
	frappe.show_alert({
		message: __('Starting WhatsApp Web client...'),
		indicator: 'blue'
	});
	
	frappe.call({
		method: 'whatsapp.whatsapp.doctype.whatsapp_device.whatsapp_device.get_qr_code',
		args: {
			device_name: frm.doc.name
		},
		callback: function(r) {
			if (r.message && r.message.success) {
				frm.reload_doc();
				frappe.show_alert({
					message: __('WhatsApp client started. QR code will appear shortly.'),
					indicator: 'green'
				});
				
				// Listen for real-time QR updates
				frappe.realtime.on('whatsapp_device_qr', function(data) {
					if (data.device === frm.doc.name) {
						frm.reload_doc();
					}
				});
				
				frappe.realtime.on('whatsapp_device_ready', function(data) {
					if (data.device === frm.doc.name) {
						frm.reload_doc();
						frappe.show_alert({
							message: __('Device connected successfully!'),
							indicator: 'green'
						});
					}
				});
			} else {
				frappe.msgprint(__('Failed to start WhatsApp client: ') + (r.message.error || 'Unknown error'));
			}
		}
	});
}

function display_qr_code(frm) {
	if (!frm.doc.qr_code) return;
	
	// Create QR code display section
	let qr_html = `
		<div class="qr-code-section" style="text-align: center; padding: 20px; border: 1px solid #ddd; border-radius: 8px; margin: 10px 0;">
			<h4>Scan QR Code with WhatsApp</h4>
			<img src="${frm.doc.qr_code}" style="max-width: 300px; height: auto;" />
			<p style="margin-top: 10px; color: #666;">
				1. Open WhatsApp on your phone<br>
				2. Go to Settings > Linked Devices<br>
				3. Tap "Link a Device"<br>
				4. Scan this QR code
			</p>
			<div style="margin-top: 15px;">
				<button class="btn btn-primary btn-sm" onclick="cur_frm.reload_doc()">Refresh Status</button>
			</div>
		</div>
	`;
	
	// Add to form
	frm.get_field('qr_code').$wrapper.html(qr_html);
}

function send_test_message(frm) {
	frappe.prompt([
		{
			fieldname: 'phone_number',
			label: 'Phone Number',
			fieldtype: 'Data',
			reqd: 1,
			description: 'Include country code (e.g., +1234567890)'
		},
		{
			fieldname: 'message',
			label: 'Test Message',
			fieldtype: 'Text',
			default: 'Hello! This is a test message from Frappe WhatsApp Integration.',
			reqd: 1
		}
	], function(values) {
		frappe.call({
			method: 'whatsapp.whatsapp.doctype.whatsapp_device.whatsapp_device.send_test_message',
			args: {
				device_name: frm.doc.name,
				phone_number: values.phone_number,
				message: values.message
			},
			callback: function(r) {
				if (r.message && r.message.success) {
					frappe.show_alert({
						message: __('Test message sent successfully'),
						indicator: 'green'
					});
				} else {
					frappe.msgprint(__('Failed to send message: ') + (r.message.error || 'Unknown error'));
				}
			}
		});
	}, 'Send Test Message');
}

function disconnect_device(frm) {
	frappe.confirm(__('Are you sure you want to disconnect this device? This will stop the WhatsApp Web client.'), function() {
		frappe.call({
			method: 'whatsapp.whatsapp.doctype.whatsapp_device.whatsapp_device.disconnect_device',
			args: {
				device_name: frm.doc.name
			},
			callback: function(r) {
				if (r.message && r.message.success) {
					frm.reload_doc();
					frappe.show_alert({
						message: __('Device disconnected and client stopped'),
						indicator: 'orange'
					});
				} else {
					frappe.msgprint(__('Failed to disconnect device: ') + (r.message.error || 'Unknown error'));
				}
			}
		});
	});
}

function set_status_indicator(frm) {
	let status = frm.doc.status;
	let indicator_color = 'red';
	let indicator_text = 'Disconnected';
	
	switch(status) {
		case 'Connected':
			indicator_color = 'green';
			indicator_text = 'Connected';
			break;
		case 'Connecting':
			indicator_color = 'orange';
			indicator_text = 'Connecting';
			break;
		default:
			indicator_color = 'red';
			indicator_text = 'Disconnected';
	}
	
	frm.dashboard.set_headline_alert(
		`<div class="indicator ${indicator_color}">${indicator_text}</div>`
	);
}

function simulate_connection(frm) {
	frappe.prompt({
		fieldname: 'phone_number',
		label: 'Phone Number',
		fieldtype: 'Data',
		default: '+1234567890',
		reqd: 1
	}, function(values) {
		frappe.call({
			method: 'whatsapp.whatsapp_client.simulate_device_connection',
			args: {
				device_name: frm.doc.name,
				phone_number: values.phone_number
			},
			callback: function(r) {
				if (r.message && r.message.success) {
					frm.reload_doc();
					frappe.show_alert({
						message: __('Device connected successfully'),
						indicator: 'green'
					});
				} else {
					frappe.msgprint(__('Failed to connect device: ') + (r.message.error || 'Unknown error'));
				}
			}
		});
	}, 'Simulate Device Connection');
}