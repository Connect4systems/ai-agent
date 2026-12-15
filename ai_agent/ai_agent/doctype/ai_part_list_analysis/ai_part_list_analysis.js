frappe.ui.form.on("AI Part List Analysis", {
	refresh(frm) {
		if (["Queued", "Running"].includes(frm.doc.status)) frm.add_custom_button(__("Check Progress"), () => frm.reload_doc());
		if (frm.doc.status !== "Ready") return;
		frm.add_custom_button(__("Review Mapping and Rows"), async () => {
			const api = "ai_agent.material_selection.";
			const { message: data } = await frappe.call({ method: api + "review", args: { name: frm.doc.name }, freeze: true });
			const esc = value => frappe.utils.escape_html(String(value ?? ""));
			const tables = ["Skip", "panel_materials", "metal_material", "other_material", "accessorise_table"];
			const tableTitles = { Skip: "Skip", panel_materials: "Panel Materials", metal_material: "Metal Material", other_material: "Other Material", accessorise_table: "Accessories" };
			const tableKeys = Object.fromEntries(Object.entries(tableTitles).map(([key, title]) => [title, key]));
			const destination = row => tableKeys[row.table] || row.table;
			const prefixes = { panel_materials: "panel", metal_material: "metal", other_material: "other" };
			const labels = { part_name: "English name", part_name_ar: "Arabic name", requested_name: "Requested accessory name", qty: "Quantity", lenght: "Length", width: "Width", hight: "Height", thickness: "Thickness", note: "Notes" };
			const letter = index => index < 26 ? String.fromCharCode(65 + index) : String.fromCharCode(64 + Math.floor(index / 26)) + String.fromCharCode(65 + index % 26);
			const columns = ["Skip", ...Array.from({ length: 60 }, (_, index) => letter(index))];
			let config = data.config;
			const newSection = () => ({ label: "Whole sheet", table: "Skip", start_row: 1, end_row: data.sheets[config.sheet]?.row_count || 1 });
			const toRow = section => ({ ...section, table: tableTitles[section.table] || "Skip", ...Object.fromEntries(Object.keys(labels).map(field => ["map_" + field, section.mapping?.[field] === undefined ? "Skip" : columns[section.mapping[field] + 1]])) });
			const sample = sheet => `<p>${__("Up to 60 source rows (Excel column letters). Inspect the workbook for later sections.")}</p><div style="max-height:240px;overflow:auto"><table class="table table-bordered"><thead><tr><th>#</th>${Array.from({ length: Math.min(data.sheets[sheet]?.columns || 0, 60) }, (_, index) => `<th>${letter(index)}</th>`).join("")}</tr></thead><tbody>${(data.sheets[sheet]?.sample || []).map((row, index) => `<tr><td>${index + 1}</td>${row.map(cell => `<td>${esc(cell)}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`;
			let mapping;
			mapping = new frappe.ui.Dialog({
				title: __("Review AI Part List Mapping"), size: "extra-large",
				fields: [
					{ fieldtype: "HTML", options: `<p>${esc(config.warnings || "")}</p><p>${__("Confirm source units match Part List units; no automatic unit conversion is applied. Select material palettes and colors below. Open each section row to edit column mappings. Missing Arabic names must be supplied in the workbook. Import adds rows and saves the draft; existing populated rows remain.")}</p>` },
					{ fieldname: "sheet", fieldtype: "Select", label: __("Workbook sheet"), options: Object.keys(data.sheets), default: config.sheet, reqd: 1, onchange() {
						const sheet = mapping?.get_value("sheet");
						if (!sheet || sheet === config.sheet) return;
						config = { sheet, sections: [] };
						mapping.fields_dict.source.$wrapper.html(sample(sheet));
						mapping.fields_dict.sections.df.data = [toRow(newSection())];
						mapping.fields_dict.sections.grid.refresh();
					} },
					{ fieldname: "source", fieldtype: "HTML", options: sample(config.sheet) },
					{ fieldtype: "Section Break", label: __("Select material palettes and colors"), description: __("Select a Color Palette for each included material table. Choose a Base Color when needed. Each import starts with blank choices. Accessories do not need a palette or color.") },
					...Object.entries(prefixes).flatMap(([table, prefix], index) => [
						...(index ? [{ fieldtype: "Column Break" }] : []),
						{ fieldname: prefix + "_color_palette", fieldtype: "Link", options: "Color Palette", label: __(tableTitles[table]) + " — " + __("Color Palette"), onchange: () => mapping?.set_value(prefix + "_base_color", null) },
						{ fieldname: prefix + "_base_color", fieldtype: "Link", options: "Material Color", label: __("Base Color"), description: __("Choose an enabled color from the selected palette."), get_query: () => ({ filters: { palette: mapping?.get_value(prefix + "_color_palette") || "", disable: 0 } }) }
					]),
					{ fieldname: "material_errors", fieldtype: "HTML" },
					{ fieldtype: "Section Break", label: __("Source sections and columns") },
					{ fieldname: "sections", fieldtype: "Table", label: __("Sections and column mapping"), data: (config.sections || []).map(toRow), fields: [
						{ fieldname: "label", fieldtype: "Data", label: __("Source section"), in_list_view: 1 },
						{ fieldname: "table", fieldtype: "Select", options: tables.map(value => ({ value: tableTitles[value], label: __(tableTitles[value]) })), label: __("Destination"), in_list_view: 1, default: "Skip", reqd: 1 },
						{ fieldname: "start_row", fieldtype: "Int", label: __("First data row"), in_list_view: 1 },
						{ fieldname: "end_row", fieldtype: "Int", label: __("Last data row"), in_list_view: 1 },
						...Object.entries(labels).map(([field, label]) => ({ fieldname: "map_" + field, fieldtype: "Select", label: __(label) + " — " + __("Excel column"), options: columns, default: "Skip" }))
					] }
				],
				primary_action_label: __("Preview Rows"),
				async primary_action(values) {
					const selected = { sheet: values.sheet, sections: (values.sections || []).map(row => ({ label: row.label, table: destination(row), start_row: row.start_row, end_row: row.end_row, color_palette: values[prefixes[destination(row)] + "_color_palette"] || "", base_color: values[prefixes[destination(row)] + "_base_color"] || "", mapping: Object.fromEntries(Object.keys(labels).filter(field => row["map_" + field] && row["map_" + field] !== "Skip").map(field => [field, columns.indexOf(row["map_" + field]) - 1])) })) };
					const missing = selected.sections.filter(section => prefixes[section.table] && !section.color_palette).map(section => __(tableTitles[section.table]));
					mapping.fields_dict.material_errors.$wrapper.html(missing.length ? `<div class="alert alert-danger">${__("Select a Color Palette for:")} ${[...new Set(missing)].map(esc).join(", ")}</div>` : "");
					if (missing.length) {
						mapping.fields_dict.material_errors.$wrapper[0].scrollIntoView({ block: "center" });
						return;
					}
					const { message: rows } = await frappe.call({ method: api + "preview", args: { name: frm.doc.name, config: selected }, freeze: true });
					if (!rows.length) return frappe.msgprint(__("No data rows found. Review your ranges and mappings."));
					mapping.hide();
					const review = new frappe.ui.Dialog({
						title: __("Review Part List Import"), size: "extra-large",
						fields: [
							{ fieldtype: "HTML", options: `<p><b>${Object.entries(tableTitles).filter(([table]) => rows.some(row => row.table === table)).map(([table, label]) => `${esc(__(label))}: ${rows.filter(row => row.table === table).length}`).join(" · ")}</b></p><p>${__("Valid rows")}: ${rows.filter(row => !row.errors.length).length} · ${__("Rows with errors (excluded)")}: ${rows.filter(row => row.errors.length).length}</p>` },
							{ fieldtype: "HTML", options: __("Only checked valid rows will be added. Verify the source row, dimensions, quantity and destination. Mark assembly parent rows if required. No Item masters are created.") },
							{ fieldname: "rows", fieldtype: "HTML", options: `<div style="max-height:500px;overflow:auto"><table class="table table-bordered"><thead><tr>${["Add", "Assembly", "Table", "Source row", "English / Request", "Arabic", "Qty", "L / W / H / T", "Palette / Color", "Errors"].map(label => `<th>${__(label)}</th>`).join("")}</tr></thead><tbody>${rows.map((row, index) => `<tr><td><input type="checkbox" data-include="${index}" ${row.errors.length ? "disabled" : "checked"}></td><td><input type="checkbox" data-assembly="${index}"></td><td>${esc(tableTitles[row.table])}</td><td>${row.source_row}</td><td>${esc(row.values.part_name || row.values.requested_name)}</td><td>${esc(row.values.part_name_ar)}</td><td>${esc(row.values.qty)}</td><td>${["lenght", "width", "hight", "thickness"].map(field => esc(row.values[field])).join(" / ")}</td><td>${esc(row.values.color_palette)} / ${esc(row.values.basic_color)}</td><td>${row.errors.map(esc).join("<br>")}</td></tr>`).join("")}</tbody></table></div>` },
							{ fieldname: "back", fieldtype: "Button", label: __("Back to Mapping"), click() { review.hide(); mapping.show(); } }
						],
						primary_action_label: __("Import Selected Rows and Save"),
						async primary_action() {
							const wrapper = review.fields_dict.rows.$wrapper;
							const selections = rows.flatMap((row, index) => wrapper.find(`input[data-include="${index}"]`).prop("checked") ? [{ key: row.key, is_assembly: !!wrapper.find(`input[data-assembly="${index}"]`).prop("checked") }] : []);
							await frappe.call({ method: api + "apply", args: { name: frm.doc.name, config: selected, selections, modified: data.modified }, freeze: true });
							review.hide();
							await frm.reload_doc();
							await frappe.set_route("Form", "Part List", frm.doc.part_list);
							if (cur_frm?.doctype === "Part List" && cur_frm.doc.name === frm.doc.part_list) await cur_frm.reload_doc();
						}
					});
					 review.show();
				}
			});
			mapping.show();
		});
	}
});
