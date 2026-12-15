import frappe
from frappe.model.document import Document


class AIPartListAnalysis(Document):
	def validate(self):
		if not self.flags.ai_agent_write:
			raise frappe.PermissionError("Use the AI Part List review workflow to change analysis records.")
