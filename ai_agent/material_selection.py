"""User-selected material palettes and colors for the AI Part List import."""

import frappe

from ai_agent import part_list

TITLES = {
	"panel_materials": "Panel Materials",
	"metal_material": "Metal Material",
	"other_material": "Other Material",
}


def validate_choices(config):
	if not isinstance(config, dict) or not isinstance(config.get("sections"), list):
		frappe.throw("Invalid section mapping.")
	missing = []
	for section in config["sections"]:
		if not isinstance(section, dict):
			frappe.throw("Invalid section mapping.")
		if section.get("table") not in TITLES:
			continue
		if not isinstance(section.get("color_palette"), str) or not section["color_palette"].strip():
			missing.append(TITLES[section["table"]] + ": Color Palette")
		if section.get("base_color") and not isinstance(section["base_color"], str):
			frappe.throw("Invalid Base Color selection.")
	if missing:
		frappe.throw("Select the material settings before previewing: " + "; ".join(dict.fromkeys(missing)))


@frappe.whitelist()
def review(name):
	data = part_list.review(name)
	# Old headers and extracted palette columns are not user selections for this import.
	for section in data["config"].get("sections", []):
		section.pop("color_palette", None)
		section.pop("base_color", None)
		section.get("mapping", {}).pop("color_palette", None)
	return data


@frappe.whitelist()
def preview(name, config):
	part_list.analysis_doc(name, write=True)
	config = frappe.parse_json(config)
	validate_choices(config)
	return part_list.preview(name, config)


@frappe.whitelist()
def apply(name, config, selections, modified):
	part_list.analysis_doc(name, write=True)
	config = frappe.parse_json(config)
	validate_choices(config)
	return part_list.apply(name, config, selections, modified)
