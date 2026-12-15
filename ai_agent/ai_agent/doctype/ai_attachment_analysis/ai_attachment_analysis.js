frappe.ui.form.on("AI Attachment Analysis", {
	refresh(frm) {
		if (!frappe.boot.ai_agent_quotation_ai_enabled) {
			frm.remove_custom_button(__("Review Products"));
			frm.set_intro(__("Quotation attachment AI is suspended. Part List AI remains available."), "yellow");
			return;
		}
		if (["Queued", "Running"].includes(frm.doc.status)) {
			frm.add_custom_button(__("Check Progress"), () => frm.reload_doc());
		}
		if (frm.doc.status !== "Ready") return;
		frm.add_custom_button(__("Review Products"), async () => {
			const { message: analysis } = await frappe.call({ method: "ai_agent.matching.review", args: { name: frm.doc.name }, freeze: true });
			const rows = analysis.rows || [];
			const escape = value => frappe.utils.escape_html(String(value || ""));
			const suggestions = rows.map((row, index) => `<div class="mb-4"><strong>${escape(row.description)}</strong>${(row.candidates || []).length ? row.candidates.map(item => `<div class="border rounded p-3 mt-2"><b>${escape(item.name)} — ${escape(item.item_name)}</b><p class="mb-1">${escape(item.match_reason)}</p><p class="text-muted mb-1">${escape((item.description || "").replace(/<[^>]*>/g, " ").slice(0, 350))} (${escape(item.stock_uom)})</p><button type="button" class="btn btn-xs btn-default" data-row="${index}" data-item="${escape(item.name)}">${__("Use this Item")}</button></div>`).join("") : `<p class="text-muted">${__("No similar permitted sales Items found. Select an Item manually below.")}</p>`}</div>`).join("");
			const dialog = new frappe.ui.Dialog({
				title: __("Review Extracted Products"), size: "extra-large",
				fields: [{ fieldtype: "HTML", options: __("Check the original drawing and Item specifications. Suggestions are possible matches, not confirmed specifications. Choose an Item, verify its quantity, and check Add below. Prices use the quotation's normal pricing rules.") },
					{ fieldname: "suggested_items", fieldtype: "HTML", options: suggestions }, {
					fieldname: "products", fieldtype: "Table", label: __("Products"), cannot_add_rows: true, cannot_delete_rows: true,
					data: rows.map((r, index) => ({ index, description: r.description, qty: r.quantity, source: r.source, suggestions: (r.candidates || []).map(i => `${i.name}: ${i.item_name}`).join("\n"), details: [r.dimensions, r.material, r.finish, r.uom, r.warnings].filter(Boolean).join("; ") })),
					fields: [
						{ fieldname: "approved", fieldtype: "Check", label: __("Add"), in_list_view: 1 },
						{ fieldname: "description", fieldtype: "Small Text", label: __("Request"), read_only: 1, in_list_view: 1 },
						{ fieldname: "item_code", fieldtype: "Link", options: "Item", label: __("Confirmed Item"), in_list_view: 1, get_query: () => ({ filters: { disabled: 0, has_variants: 0, is_sales_item: 1 } }) },
						{ fieldname: "qty", fieldtype: "Float", label: __("Quantity"), in_list_view: 1 },
						{ fieldname: "source", fieldtype: "Small Text", label: __("Source"), read_only: 1 },
						{ fieldname: "suggestions", fieldtype: "Small Text", label: __("Possible Items (verify specifications)"), read_only: 1 },
						{ fieldname: "details", fieldtype: "Small Text", label: __("Specifications / Warnings"), read_only: 1 },
						{ fieldname: "index", fieldtype: "Int", hidden: 1 }
					]
				}],
				primary_action_label: __("Add Approved Products"),
				async primary_action(values) {
					const selections = (values.products || []).filter(r => r.approved).map(r => ({ index: r.index, item_code: r.item_code, qty: r.qty }));
					await frappe.call({ method: "ai_agent.quotation.apply", args: { name: frm.doc.name, selections }, freeze: true });
					dialog.hide();
					frappe.set_route("Form", "Quotation", frm.doc.quotation);
				}
			});
			dialog.show();
			dialog.fields_dict.suggested_items.$wrapper.on("click", "button[data-item]", function () {
				const index = Number(this.dataset.row);
				const row = dialog.fields_dict.products.grid.get_data().find(product => product.index === index);
				if (row) {
					row.item_code = this.dataset.item;
					dialog.fields_dict.products.grid.refresh();
					frappe.show_alert({ message: __("Item selected. Verify specifications and check Add to approve."), indicator: "blue" });
				}
			});
		});
	}
});
