"""Install site-scoped integration without modifying ERPNext or restarting shared workers."""

from pathlib import Path

import frappe


def sync_client_scripts():
	_sync_script("AI Agent - Quotation Attachments", "Quotation", "quotation.js")
	if frappe.db.exists("DocType", "Part List"):
		_sync_script("AI Agent - Part List Import", "Part List", "part_list.js")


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
