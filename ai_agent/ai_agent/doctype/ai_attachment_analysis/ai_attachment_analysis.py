import frappe
from frappe.model.document import Document


class AIAttachmentAnalysis(Document):
	def validate(self):
		if not self.flags.ai_agent_write:
			raise frappe.PermissionError(
				"Analysis records can only be changed through the AI review workflow."
			)
