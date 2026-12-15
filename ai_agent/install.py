"""Install site-scoped integration without modifying ERPNext or restarting shared workers."""

from pathlib import Path

import frappe


def sync_client_scripts():
	suspend_quotation()
	if frappe.db.exists("DocType", "Part List"):
		_sync_script("AI Agent - Part List Import", "Part List", "part_list.js")


def suspend_quotation():
	"""Also block older already-loaded workers, without restarting shared services."""
	settings = frappe.get_single("AI Agent Settings")
	blocked_role = "__AI_QUOTATION_SUSPENDED__"
	if settings.allowed_roles != blocked_role:
		frappe.defaults.set_global_default(
			"ai_agent_quotation_roles_before_suspend",
			settings.allowed_roles or "Sales User\nSales Manager\nSystem Manager",
		)
		settings.allowed_roles = blocked_role
		settings.save()
	name = "AI Agent - Quotation Attachments"
	if frappe.db.exists("Client Script", name):
		doc = frappe.get_doc("Client Script", name)
		doc.enabled = 0
		doc.save()
	frappe.clear_cache(doctype="Quotation")
	frappe.clear_cache(doctype="AI Attachment Analysis")


def _sync_script(name, doctype, filename):
	values = {
		"dt": doctype,
		"view": "Form",
		"enabled": 1,
		"script": (Path(__file__).parent / "public" / "js" / filename).read_text(),
	}
	if frappe.db.exists("Client Script", name):
		doc = frappe.get_doc("Client Script", name)
		doc.update(values)
		doc.save()
	else:
		doc = frappe.get_doc({"doctype": "Client Script", "name": name, **values})
		doc.insert()
	frappe.clear_cache(doctype=doctype)
