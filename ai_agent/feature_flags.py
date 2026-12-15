"""Quotation AI stays suspended until explicitly approved for reactivation."""

import frappe

QUOTATION_AI_ENABLED = False


class QuotationAISuspended(frappe.PermissionError):
	pass


def require_quotation_ai():
	if not QUOTATION_AI_ENABLED:
		raise QuotationAISuspended("Quotation attachment AI is suspended. Part List AI remains available.")
