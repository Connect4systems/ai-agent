frappe.ui.form.on("Quotation", {
	refresh(frm) {
		if (!frappe.boot.ai_agent_quotation_ai_enabled) {
			frm.remove_custom_button(__("Read Project Attachments"));
			return;
		}
		if (frm.is_new() || frm.doc.docstatus !== 0 || !frm.perm[0]?.write) return;
		frm.add_custom_button(__("Read Project Attachments"), async () => {
			const { message: files } = await frappe.call({ method: "ai_agent.quotation.attachments", args: { name: frm.doc.name } });
			if (!files.length) return frappe.msgprint(__("Attach PDF drawings or PNG/JPG images to this quotation first."));
			const dialog = new frappe.ui.Dialog({
				title: __("Read Project Attachments"),
				fields: [{ fieldtype: "HTML", options: __("Selected documents will be sent to the configured AI provider. Review all extracted quantities, dimensions and Item specifications before adding rows.") },
					{ fieldname: "files", fieldtype: "MultiCheck", label: __("Attachments"), options: files.map(f => ({ label: f.file_name, value: f.name })) }],
				primary_action_label: __("Analyze"),
				async primary_action(values) {
					const { message: name } = await frappe.call({ method: "ai_agent.quotation.start", args: { name: frm.doc.name, files: values.files || [] }, freeze: true });
					dialog.hide();
					frappe.show_alert({ message: __("Analysis queued. Open it to check progress and review results."), indicator: "blue" });
					frappe.set_route("Form", "AI Attachment Analysis", name);
				}
			});
			dialog.show();
		});
	}
});
