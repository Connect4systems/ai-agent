"""Mapping boundaries and Part List permission rules without a Frappe installation."""

import copy
import types
import unittest
from unittest.mock import Mock, patch

from test_quotation import frappe

from ai_agent import part_list


class MappingFailureTests(unittest.TestCase):
	def test_provider_errors_do_not_expose_response_or_credentials(self):
		for status in (400, 401, 403, 404, 429, 503):
			with self.subTest(status=status):
				error = RuntimeError("secret-key and private workbook contents")
				error.response = types.SimpleNamespace(status_code=status)
				message = part_list.mapping_error_message(error, "provider")
				self.assertIn("HTTP", message)
				self.assertNotIn("secret-key", message)
				self.assertNotIn("private workbook", message)

	def test_timeout_does_not_blame_workbook(self):
		message = part_list.mapping_error_message(TimeoutError(), "provider")
		self.assertIn("timed out", message)
		self.assertNotIn("workbook", message)

	def test_failed_job_saves_actionable_provider_error(self):
		doc = Mock(part_list="PART-1", source_file="FILE-1", source_hash="digest")
		error = RuntimeError("private provider response")
		error.response = types.SimpleNamespace(status_code=429)
		with (
			patch.object(frappe, "set_user", create=True),
			patch.object(frappe, "get_doc", return_value=doc, create=True),
			patch.object(frappe, "get_single", return_value=Mock(enabled=True), create=True),
			patch.object(frappe, "db", create=True),
			patch.object(part_list, "part_list"),
			patch.object(part_list, "workbook", return_value=({"Sheet": [["Panel"]]}, "digest")),
			patch.object(part_list.requests, "post", side_effect=error, create=True),
		):
			part_list.analyze("ANALYSIS-1", "user@example.com")
		values = doc.db_set.call_args.args[0]
		self.assertEqual(values["status"], "Failed")
		self.assertIn("429", values["error_message"])
		self.assertIn("billing", values["error_message"])
		self.assertNotIn("private provider response", values["error_message"])

	def test_validation_failure_is_distinct_from_provider_failure(self):
		message = part_list.mapping_error_message(ValueError("private cell"), "validation")
		self.assertIn("validation", message)
		self.assertNotIn("private cell", message)


class MaterialSelectionTests(unittest.TestCase):
	def test_color_is_optional_under_existing_part_list_rules(self):
		from ai_agent.material_selection import validate_choices

		validate_choices({"sections": [{"table": "panel_materials", "color_palette": "LPL"}]})

	def test_excel_palette_column_does_not_replace_user_selection(self):
		from ai_agent.material_selection import validate_choices

		with patch.object(frappe, "throw", side_effect=ValueError, create=True):
			with self.assertRaises(ValueError):
				validate_choices(
					{
						"sections": [
							{
								"table": "metal_material",
								"mapping": {"color_palette": 4},
								"base_color": "Black",
							}
						]
					}
				)

	def test_explicit_palette_and_color_are_accepted(self):
		from ai_agent.material_selection import validate_choices

		validate_choices(
			{
				"sections": [
					{"table": "panel_materials", "color_palette": "LPL", "base_color": "White"},
					{"table": "Skip"},
					{"table": "accessorise_table"},
				]
			}
		)

	def test_review_removes_inherited_material_choices(self):
		from ai_agent.material_selection import review

		data = {
			"config": {
				"sections": [
					{
						"table": "panel_materials",
						"color_palette": "LPL",
						"base_color": "White",
						"mapping": {"part_name": 0, "color_palette": 4},
					}
				]
			}
		}
		with patch.object(part_list, "review", return_value=data):
			result = review("ANALYSIS-1")
		section = result["config"]["sections"][0]
		self.assertNotIn("color_palette", section)
		self.assertNotIn("base_color", section)
		self.assertNotIn("color_palette", section["mapping"])
		self.assertEqual(section["mapping"]["part_name"], 0)


class MappingTests(unittest.TestCase):
	def test_missing_palette_stops_accessories_only_preview(self):
		from ai_agent.part_list_review import require_palettes

		config = {
			"sections": [
				{"table": "panel_materials", "mapping": {}},
				{"table": "accessorise_table", "mapping": {}},
			]
		}
		with patch.object(frappe, "throw", side_effect=ValueError, create=True):
			with self.assertRaises(ValueError):
				require_palettes(config)

	def test_explicit_skip_and_accessories_need_no_palette(self):
		from ai_agent.part_list_review import require_palettes

		require_palettes({"sections": [{"table": "Skip"}, {"table": "accessorise_table"}]})

	def test_material_palette_can_come_from_column_or_selection(self):
		from ai_agent.part_list_review import require_palettes

		require_palettes(
			{
				"sections": [
					{"table": "panel_materials", "color_palette": "LPL"},
					{"table": "metal_material", "mapping": {"color_palette": 4}},
				]
			}
		)

	def setUp(self):
		self.book = {"Part L.": [["Name", "Arabic", "Qty"], ["Panel", "لوح", 4], ["Hinge", "", 2]]}
		self.config = {
			"sheet": "Part L.",
			"sections": [
				{
					"table": "panel_materials",
					"start_row": 2,
					"end_row": 2,
					"mapping": {"part_name": 0, "part_name_ar": 1, "qty": 2},
				}
			],
		}

	def test_source_numbers_and_names_are_not_generated(self):
		original = copy.deepcopy(self.book)
		part_list.validate_config(self.config, self.book)
		self.assertEqual(self.book, original)

	def test_overlapping_sections_are_rejected(self):
		self.config["sections"].append(copy.deepcopy(self.config["sections"][0]))
		with self.assertRaisesRegex(ValueError, "overlap"):
			part_list.validate_config(self.config, self.book)

	def test_mapping_cannot_use_same_column_twice(self):
		self.config["sections"][0]["mapping"]["qty"] = 0
		with self.assertRaisesRegex(ValueError, "once"):
			part_list.validate_config(self.config, self.book)

	def test_out_of_range_and_boolean_ranges_are_rejected(self):
		for start, end in [(0, 1), (2, 4), (True, 2), (3, 2)]:
			with self.subTest(start=start, end=end):
				self.config["sections"][0].update(start_row=start, end_row=end)
				with self.assertRaises(ValueError):
					part_list.validate_config(self.config, self.book)

	def test_unknown_fields_and_boolean_columns_are_rejected(self):
		for mapping in ({"item_code": 0}, {"qty": True}):
			self.config["sections"][0]["mapping"] = mapping
			with self.assertRaises(ValueError):
				part_list.validate_config(self.config, self.book)

	def test_cannot_import_a_different_sheet(self):
		self.config["sheet"] = "Invented"
		with self.assertRaises(ValueError):
			part_list.validate_config(self.config, self.book)

	def test_context_retains_zero_and_omits_no_sheet_counts(self):
		context = part_list.mapping_context({"Import": [["Part", 0, 2], ["Accessories"]]})
		self.assertEqual(context[0]["sample_rows"][0]["cells"][1], "0")
		self.assertEqual(context[0]["total_rows"], 2)


class PartListPermissionTests(unittest.TestCase):
	def test_disallowed_role_cannot_load_part_list(self):
		settings = Mock()
		settings.get.return_value = "Technical\nPM"
		with patch.multiple(
			frappe,
			create=True,
			session=types.SimpleNamespace(user="sales@example.com"),
			get_single=Mock(return_value=settings),
			get_roles=Mock(return_value=["Sales User"]),
			get_doc=Mock(),
		):
			with self.assertRaises(frappe.PermissionError):
				part_list.part_list("PL-1")
			frappe.get_doc.assert_not_called()

	def test_technical_role_still_requires_document_write_permission(self):
		settings = Mock()
		settings.get.return_value = "Technical"
		doc = Mock(docstatus=0)
		doc.check_permission.side_effect = frappe.PermissionError
		with patch.multiple(
			frappe,
			create=True,
			session=types.SimpleNamespace(user="technical@example.com"),
			get_single=Mock(return_value=settings),
			get_roles=Mock(return_value=["Technical"]),
			get_doc=Mock(return_value=doc),
		):
			with self.assertRaises(frappe.PermissionError):
				part_list.part_list("PL-1", write=True)
			doc.check_permission.assert_called_once_with("write")
