frappe.ui.form.on("Part List", {
	refresh(frm) {
		if (!frm.is_new() && frappe.model.can_read("AI Part List Analysis")) {
			frm.add_custom_button(__("View AI Imports"), () => frappe.set_route("List", "AI Part List Analysis", { part_list: frm.doc.name }));
		}
		if (frm.is_new() || frm.doc.docstatus !== 0 || frm.read_only || !frm.perm[0]?.write) return;
		frm.add_custom_button(__("AI Import Attachment"), async () => {
			if (frm.is_dirty()) return frappe.msgprint(__("Save the Part List before starting AI import."));
			const open = async (selected) => {
				const { message: files } = await frappe.call({ method: "ai_agent.part_list.attachments", args: { name: frm.doc.name } });
				const choices = files.map(file => ({ label: file.file_name, value: file.name }));
				const dialog = new frappe.ui.Dialog({
					title: __("AI Part List Import"),
					fields: [
						{ fieldtype: "HTML", options: __("AI will receive spreadsheet samples and suggest one sheet, sections and column mappings. Review the suggestions before importing. Original numbers are copied by the spreadsheet reader. No Items are created.") },
						{ fieldname: "source_file", fieldtype: "Select", label: __("Attached workbook"), options: choices, default: selected || choices[0]?.value, reqd: 1 },
						{ fieldname: "upload", fieldtype: "Button", label: __("Upload Excel workbook"), click: () => new frappe.ui.FileUploader({ doctype: "Part List", docname: frm.doc.name, is_private: 1, restrictions: { allowed_file_types: [".xls", ".xlsx"] }, on_success(file) { dialog.hide(); open(file.name); } }) }
					],
					primary_action_label: __("Analyze Workbook"),
					async primary_action(values) {
						const { message: name } = await frappe.call({ method: "ai_agent.part_list.start", args: { name: frm.doc.name, file_name: values.source_file }, freeze: true });
						dialog.hide();
						frappe.set_route("Form", "AI Part List Analysis", name);
					}
				});
				dialog.show();
			};
			await open();
		});
	}
});
