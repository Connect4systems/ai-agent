"""Permission and extraction checks runnable without a Frappe installation."""

import importlib
import sys
import types
import unittest
from unittest.mock import Mock, patch

frappe = types.ModuleType("frappe")
frappe.whitelist = lambda: lambda function: function
frappe.PermissionError = type("PermissionError", (Exception,), {})
sys.modules.setdefault("frappe", frappe)
sys.modules.setdefault("requests", types.ModuleType("requests"))
workflow = importlib.import_module("ai_agent.quotation")


class ExtractionTests(unittest.TestCase):
	def test_reference_in_description_beats_generic_name(self):
		references, keywords = workflow.search_terms("Archi touch chair A2501")
		exact = workflow.rank_candidate(
			{"name": "S-10042", "item_name": "Medium Back Chair", "description": "Dimensions: A2501"},
			references,
			keywords,
		)
		generic = workflow.rank_candidate({"name": "S-OTHER", "item_name": "Chair"}, references, keywords)
		self.assertGreater(exact[0], generic[0])
		self.assertIn("a2501", exact[1])

	def test_references_keep_hyphens_and_arabic_keywords(self):
		references, keywords = workflow.search_terms("كرسي TYPE-CH5 ARC-WCH-002")
		self.assertEqual(references, ["type-ch5", "arc-wch-002"])
		self.assertIn("كرسي", keywords)

	def test_reference_does_not_match_longer_code(self):
		score, _ = workflow.rank_candidate({"name": "A25010"}, ["a2501"], [])
		self.assertEqual(score, 0)

	def test_unknown_quantity_is_preserved(self):
		row = workflow.validate_rows([{"description": "Desk", "quantity": None}])[0]
		self.assertIsNone(row["quantity"])

	def test_invalid_quantities_are_rejected(self):
		for quantity in (-1, 0, True, float("inf"), float("nan"), "20"):
			with self.subTest(quantity=quantity), self.assertRaises(ValueError):
				workflow.validate_rows([{"description": "Desk", "quantity": quantity}])

	def test_missing_description_is_rejected(self):
		with self.assertRaises(ValueError):
			workflow.validate_rows([{"description": "", "quantity": 1}])


class PermissionTests(unittest.TestCase):
	def test_no_item_read_permission_returns_no_suggestions(self):
		from ai_agent import matching

		with patch.object(matching.frappe, "has_permission", return_value=False, create=True), patch.object(
			matching.frappe, "get_list", create=True
		) as query:
			self.assertEqual(matching.find_candidates("chair A2501"), [])
			query.assert_not_called()

	def setUp(self):
		self.settings = types.SimpleNamespace(allowed_roles="Sales User")
		self.context = patch.multiple(
			workflow.frappe,
			create=True,
			session=types.SimpleNamespace(user="sales@example.com"),
			get_single=Mock(return_value=self.settings),
			get_roles=Mock(return_value=["Sales User"]),
			get_doc=Mock(),
		)
		self.context.start()
		self.addCleanup(self.context.stop)

	def test_disallowed_role_cannot_access_quotation(self):
		workflow.frappe.get_roles.return_value = ["Website User"]
		with self.assertRaises(frappe.PermissionError):
			workflow.quotation("Q-1")
		workflow.frappe.get_doc.assert_not_called()

	def test_guest_is_rejected(self):
		with self.assertRaises(frappe.PermissionError):
			workflow.require_ai_role("Guest")

	def test_quotation_write_permission_is_required(self):
		doc = Mock(docstatus=0)
		doc.check_permission.side_effect = frappe.PermissionError
		workflow.frappe.get_doc.return_value = doc
		with self.assertRaises(frappe.PermissionError):
			workflow.quotation("Q-1", write=True)
		doc.check_permission.assert_called_once_with("write")

	def test_attachment_from_other_quotation_is_rejected(self):
		doc = Mock(attached_to_doctype="Quotation", attached_to_name="Q-2")
		workflow.frappe.get_doc.return_value = doc
		with patch.object(workflow.frappe, "throw", side_effect=ValueError, create=True):
			with self.assertRaises(ValueError):
				workflow.checked_file("Q-1", "FILE-1")
		doc.check_permission.assert_called_once_with("read")


if __name__ == "__main__":
	unittest.main()
