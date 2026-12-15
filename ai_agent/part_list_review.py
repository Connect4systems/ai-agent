"""Review endpoints with explicit palette setup before any material import preview."""

import frappe

from ai_agent import part_list

TITLES = {
	"panel_materials": "Panel Materials",
	"metal_material": "Metal Material",
	"other_material": "Other Material",
}


def require_palettes(config):
	if not isinstance(config, dict) or not isinstance(config.get("sections"), list):
		frappe.throw("Invalid section mapping.")
	missing = set()
	for section in config.get("sections", []):
		if not isinstance(section, dict):
			frappe.throw("Invalid section mapping.")
		if (
			section.get("table") in TITLES
			and not section.get("color_palette")
			and "color_palette" not in section.get("mapping", {})
		):
			missing.add(TITLES[section["table"]])
	if missing:
		frappe.throw(
			"Choose a Color Palette for "
			+ ", ".join(sorted(missing))
			+ " before previewing. To exclude a material section, explicitly set its destination to Skip."
		)


@frappe.whitelist()
def review(name):
	data = part_list.review(name)
	analysis = part_list.analysis_doc(name)
	doc = part_list.part_list(analysis.part_list)
	data["defaults"] = {
		prefix + "_" + field: doc.get(prefix + "_" + field)
		for prefix in part_list.PREFIXES.values()
		for field in ("color_palette", "base_color")
	}
	return data


@frappe.whitelist()
def preview(name, config):
	part_list.analysis_doc(name, write=True)
	config = frappe.parse_json(config)
	require_palettes(config)
	return part_list.preview(name, config)


@frappe.whitelist()
def apply(name, config, selections, modified):
	part_list.analysis_doc(name, write=True)
	config = frappe.parse_json(config)
	require_palettes(config)
	return part_list.apply(name, config, selections, modified)
